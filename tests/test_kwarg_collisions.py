"""V39 (ADR 0038): f(x=..., **kwargs) must not raise "multiple values for
keyword argument 'x'" when the caller passes x.

Fixed: CPU get_global_solar_irradiance_using_epw(show_plot=...), GPU
get_sky_view_factor_map(mode=...), legacy get_sky_view_factor_map_gpu
(elevation_min/max_degrees=..., mode=...). A static scan guards against new
cases; the remaining hits are reviewed and listed below.
"""
import ast
import glob
import os
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

import voxcity

SRC = os.path.dirname(voxcity.__file__)

# Reviewed: keys a caller has no reason to pass (per-timestep values computed
# by the wrapper, exporter base names given positionally, internal plumbing).
REVIEWED = {
    ("exporter/envimet.py", "export", "export_inx", "file_basename"),
    ("exporter/palm.py", "export", "export_palm", "domain_name"),
    ("generator/pipeline.py", "build_grids", "get_canopy_height_grid", "land_cover_like"),
    ("utils/basemaps.py", "add_static_basemap", "ctx.add_basemap", "source"),
    ("simulator_gpu/visibility/integration.py", "get_sky_view_factor_map", "get_view_index_gpu", "obj_default_name"),
    ("simulator_gpu/solar/integration/ground.py", "get_direct_solar_irradiance_map", "_export_irradiance_to_obj", "output_name"),
    ("simulator_gpu/solar/integration/ground.py", "get_diffuse_solar_irradiance_map", "_export_irradiance_to_obj", "output_name"),
    ("simulator_gpu/solar/integration/ground.py", "get_global_solar_irradiance_map", "_export_irradiance_to_obj", "output_name"),
    ("simulator_gpu/solar/integration/ground.py", "get_direct_solar_irradiance_map", "_compute_ground_irradiance_with_reflections", "diffuse_irradiance"),
}
PER_TIMESTEP = {"azimuth_degrees_ori", "elevation_degrees", "direct_normal_irradiance",
                "diffuse_irradiance", "weather_df", "lon", "lat", "tz"}


def _scan():
    hits = set()
    for path in sorted(glob.glob(os.path.join(SRC, "**", "*.py"), recursive=True)):
        rel = os.path.relpath(path, SRC).replace(os.sep, "/")
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for fn in ast.walk(tree):
            if not isinstance(fn, ast.FunctionDef) or not fn.args.kwarg:
                continue
            kw = fn.args.kwarg.arg
            named = {a.arg for a in fn.args.args + fn.args.kwonlyargs}
            pops = []
            for n in ast.walk(fn):
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and isinstance(n.func.value, ast.Name) and n.func.value.id == kw
                        and n.func.attr == "pop" and n.args and isinstance(n.args[0], ast.Constant)):
                    pops.append((n, n.args[0].value))
            for call in ast.walk(fn):
                if not isinstance(call, ast.Call):
                    continue
                if not any(k.arg is None and isinstance(k.value, ast.Name) and k.value.id == kw
                           for k in call.keywords):
                    continue
                inside = {id(x) for x in ast.walk(call)}
                for k in call.keywords:
                    if k.arg is None or k.arg in named:
                        continue
                    removed = any(key == k.arg and (p.lineno < call.lineno or id(p) in inside)
                                  for p, key in pops)
                    if not removed:
                        hits.add((rel, fn.name, ast.unparse(call.func), k.arg))
    return hits


def test_no_unreviewed_keyword_collisions():
    new = {h for h in _scan() if h not in REVIEWED and h[3] not in PER_TIMESTEP}
    assert not new, sorted(new)


def test_fixed_collisions_are_gone():
    hits = _scan()
    for bad in [
        ("simulator/solar/integration.py", "get_global_solar_irradiance_using_epw",
         "get_global_solar_irradiance_map", "show_plot"),
        ("simulator_gpu/visibility/integration.py", "get_sky_view_factor_map", "get_view_index_gpu", "mode"),
        ("simulator_gpu/visibility/integration.py", "get_sky_view_factor_map_gpu", "get_view_index_gpu", "elevation_min_degrees"),
        ("simulator_gpu/visibility/integration.py", "get_sky_view_factor_map_gpu", "get_view_index_gpu", "elevation_max_degrees"),
        ("simulator_gpu/visibility/integration.py", "get_sky_view_factor_map_gpu", "get_view_index_gpu", "mode"),
    ]:
        assert bad not in hits, bad


def _epw_df():
    dates = pd.date_range("2023-01-01", periods=8760, freq="h")
    return pd.DataFrame({"DNI": [300.0] * 8760, "DHI": [100.0] * 8760}, index=dates)


@pytest.mark.parametrize("passed,expected", [({}, True), ({"show_plot": False}, False),
                                             ({"show_plot": True}, True)])
def test_epw_instantaneous_accepts_show_plot(passed, expected):
    from voxcity.simulator.solar import integration
    seen = {}

    def fake_map(voxcity, az, el, dni, dhi, show_plot=False, **kw):
        seen["show_plot"] = show_plot
        seen["kw"] = kw
        return np.zeros((2, 2))

    vc = MagicMock()
    vc.extras = {}
    with patch.object(integration, "read_epw_for_solar_simulation",
                      return_value=(_epw_df(), 139.0, 35.0, 9.0, 10.0)), \
            patch.object(integration, "get_global_solar_irradiance_map", fake_map):
        out = integration.get_global_solar_irradiance_using_epw(
            vc, calc_type="instantaneous", epw_file_path="fake.epw",
            calc_time="06-21 12:00:00", **passed)
    assert out.shape == (2, 2)
    assert seen["show_plot"] is expected
    assert "show_plot" not in seen["kw"]


@pytest.mark.gpu
def test_gpu_svf_mode_and_legacy_elevation_kwargs():
    pytest.importorskip("taichi")
    import voxcity.simulator_gpu.visibility.integration as gpu
    from tests.conftest import make_city
    city = make_city(shape=(8, 8, 8), meshsize=2.0)
    city.voxels.classes[:, :, 0] = 1
    city.voxels.classes[3:5, 3:5, 1:5] = -3
    base = gpu.get_sky_view_factor_map(city, N_azimuth=8, N_elevation=4)
    with_mode = gpu.get_sky_view_factor_map(city, N_azimuth=8, N_elevation=4, mode="green")
    np.testing.assert_array_equal(base, with_mode)
    legacy = gpu.get_sky_view_factor_map_gpu(city, n_azimuth=8, n_elevation=4)
    np.testing.assert_array_equal(base, legacy)
    legacy_hi = gpu.get_sky_view_factor_map_gpu(
        city, n_azimuth=8, n_elevation=4, elevation_min_degrees=30, mode="green")
    assert not np.allclose(legacy_hi, legacy, equal_nan=True)
