"""V36 (ADR 0035): visibility entry points warn on unknown kwargs."""
import ast
import inspect
import warnings

import numpy as np
import pytest

from voxcity.utils.kwargs_check import warn_unknown_kwargs
import voxcity.simulator.visibility.view as cpu_view
import voxcity.simulator.visibility.landmark as cpu_landmark

from tests.conftest import make_city

CPU_TARGETS = [
    (cpu_view, "get_view_index", "_GET_VIEW_INDEX_KWARGS"),
    (cpu_view, "get_sky_view_factor_map", "_GET_SKY_VIEW_FACTOR_MAP_KWARGS"),
    (cpu_view, "get_surface_view_factor", "_GET_SURFACE_VIEW_FACTOR_KWARGS"),
    (cpu_landmark, "get_landmark_visibility_map", "_GET_LANDMARK_VISIBILITY_MAP_KWARGS"),
    (cpu_landmark, "get_surface_landmark_visibility", "_GET_SURFACE_LANDMARK_VISIBILITY_KWARGS"),
]
GPU_NAMES = [name for _, name, _ in CPU_TARGETS]


def _gpu_module():
    pytest.importorskip("taichi")
    import voxcity.simulator_gpu.visibility.integration as gpu
    return gpu


def _msgs(records):
    return [str(w.message) for w in records if "unknown keyword argument" in str(w.message)]


def _read_keys(module, func_name):
    """Keys the function (and same-module callees it forwards **kwargs to) reads."""
    tree = ast.parse(inspect.getsource(module))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

    def keys(name, seen):
        if name in seen or name not in funcs:
            return set()
        seen.add(name)
        node = funcs[name]
        kw = node.args.kwarg.arg if node.args.kwarg else None
        out = set()
        if kw is None:
            return out
        for n in ast.walk(node):
            if isinstance(n, ast.Call):
                f = n.func
                if (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                        and f.value.id == kw and f.attr in ("get", "pop", "setdefault")
                        and n.args and isinstance(n.args[0], ast.Constant)):
                    out.add(n.args[0].value)
                for k in n.keywords:
                    if k.arg is None and isinstance(k.value, ast.Name) and k.value.id == kw:
                        callee = ast.unparse(f).split(".")[-1]
                        assert callee in funcs, f"{name} forwards **{kw} to unknown {callee}"
                        cn = funcs[callee]
                        out |= {a.arg for a in cn.args.args + cn.args.kwonlyargs}
                        out |= keys(callee, seen)
            elif (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name)
                  and n.value.id == kw and isinstance(n.slice, ast.Constant)):
                out.add(n.slice.value)
        return out

    node = funcs[func_name]
    named = {a.arg for a in node.args.args + node.args.kwonlyargs}
    return keys(func_name, set()) - named - {"voxcity"}


@pytest.mark.parametrize("module,name,const", CPU_TARGETS)
def test_cpu_known_set_covers_every_key_read(module, name, const):
    read = _read_keys(module, name)
    assert read, name
    assert read <= getattr(module, const), sorted(read - getattr(module, const))


@pytest.mark.gpu
@pytest.mark.parametrize("name", GPU_NAMES)
def test_gpu_known_set_covers_every_key_read(name):
    gpu = _gpu_module()
    const = getattr(gpu, "_" + name.upper() + "_KWARGS")
    read = _read_keys(gpu, name)
    assert read <= const, sorted(read - const)


def _call_expect_warning(fn, **kwargs):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        try:
            fn(None, **kwargs)
        except Exception:
            pass  # voxcity=None fails after the up-front check
    return _msgs(rec)


@pytest.mark.parametrize("module,name,const", CPU_TARGETS)
def test_cpu_typo_warns_before_any_work(module, name, const):
    msgs = _call_expect_warning(getattr(module, name), colourmap='viridis')
    assert len(msgs) == 1
    assert msgs[0].startswith(f"{name}() got an unknown keyword argument 'colourmap'")
    assert "Did you mean 'colormap'?" in msgs[0]


@pytest.mark.gpu
@pytest.mark.parametrize("name", GPU_NAMES)
def test_gpu_typo_warns_before_any_work(name):
    gpu = _gpu_module()
    msgs = _call_expect_warning(getattr(gpu, name), colourmap='viridis')
    assert len(msgs) == 1 and "Did you mean 'colormap'?" in msgs[0]


def test_cpu_svf_known_kwargs_compute_without_warning():
    shape = (6, 6, 6)
    city = make_city(shape=shape, meshsize=2.0)
    city.voxels.classes[:, :, 0] = 1  # ground
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        svf = cpu_view.get_sky_view_factor_map(
            city, show_plot=False, N_azimuth=4, N_elevation=2, view_point_height=1.5)
    assert _msgs(rec) == []
    assert svf.shape == shape[:2]
    assert np.isfinite(svf).any()


def test_internal_forwarding_is_not_reported():
    """Diffuse irradiance forwards its own options to the SVF map on purpose."""
    ns = {"__name__": "voxcity.simulator.solar.fake", "warn": warn_unknown_kwargs}
    exec(
        "def public(**kw):\n"
        "    return warn('public', kw, {'a'})\n"
        "def internal_caller():\n"
        "    return public(a=1, diffuse_irradiance=2)\n",
        ns,
    )
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        unknown = ns["internal_caller"]()
    assert unknown == ["diffuse_irradiance"]
    assert _msgs(rec) == []


def test_user_call_is_reported_and_points_at_user_line():
    def public(**kw):
        return warn_unknown_kwargs("public", kw, {"alpha"})

    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        public(alpah=1)
    (w,) = [w for w in rec if "unknown keyword" in str(w.message)]
    assert w.filename == __file__
    assert "Did you mean 'alpha'?" in str(w.message)


def test_internal_skip_can_be_disabled():
    ns = {"__name__": "voxcity.x", "warn": warn_unknown_kwargs}
    exec("def public(**kw):\n    return warn('p', kw, (), skip_internal_callers=False)\n"
         "def caller():\n    return public(z=1)\n", ns)
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        ns["caller"]()
    assert len(_msgs(rec)) == 1


def test_cpu_diffuse_irradiance_does_not_warn_through_svf():
    """The SVF call inside diffuse irradiance gets the caller's whole option
    dict; that internal forwarding must not be reported as a user typo."""
    from voxcity.simulator.solar.radiation import get_diffuse_solar_irradiance_map
    city = make_city(shape=(6, 6, 6), meshsize=2.0)
    city.voxels.classes[:, :, 0] = 1  # ground
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        out = get_diffuse_solar_irradiance_map(
            city, diffuse_irradiance=100.0, show_plot=False, N_azimuth=4, N_elevation=2,
            # what get_cumulative_global_solar_irradiance forwards: not an SVF key
            start_time="01-01 05:00:00")
    # The SVF call stays silent. Since V43 (ADR 0043) the diffuse entry point
    # itself reports the key once, because this test calls it directly; the
    # real forwarding path (cumulative -> diffuse) is internal and stays
    # silent, see tests/test_unknown_kwargs_solar.py.
    assert not any("get_sky_view_factor_map" in m for m in _msgs(rec))
    assert _msgs(rec) == [
        "get_diffuse_solar_irradiance_map() got an unknown keyword argument "
        "'start_time'; it is ignored."]
    assert np.isfinite(out).any()
    assert np.nanmax(out) <= 100.0 + 1e-9
