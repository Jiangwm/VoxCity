"""V43 (ADR 0043): solar entry points warn on unknown keyword arguments."""
import ast
import importlib
import warnings
from pathlib import Path

import numpy as np
import pytest

from tests.kwargs_harvest import harvest
from tests.test_cumulative_solar_hourly_fastpath import _KW, _df
from tests.test_cumulative_solar_hourly_fastpath import _city as _cum_city
from tests.test_sun_below_horizon import _city

CPU = "voxcity.simulator.solar."
GPU = "voxcity.simulator_gpu.solar.integration."
ENTRIES = [
    (CPU + "radiation", "get_direct_solar_irradiance_map"),
    (CPU + "radiation", "get_diffuse_solar_irradiance_map"),
    (CPU + "radiation", "get_global_solar_irradiance_map"),
    (CPU + "radiation", "get_building_solar_irradiance"),
    (CPU + "temporal", "get_cumulative_global_solar_irradiance"),
    (CPU + "temporal", "get_cumulative_building_solar_irradiance"),
    (CPU + "integration", "get_global_solar_irradiance_using_epw"),
    (CPU + "integration", "get_building_global_solar_irradiance_using_epw"),
    (GPU + "ground", "get_direct_solar_irradiance_map"),
    (GPU + "ground", "get_diffuse_solar_irradiance_map"),
    (GPU + "ground", "get_global_solar_irradiance_map"),
    (GPU + "ground", "get_cumulative_global_solar_irradiance"),
    (GPU + "ground", "get_sunlight_hours"),
    (GPU + "building", "get_building_solar_irradiance"),
    (GPU + "building", "get_cumulative_building_solar_irradiance"),
    (GPU + "building", "get_building_sunlight_hours"),
    (GPU + "building", "get_building_global_solar_irradiance_using_epw"),
    (GPU + "volumetric", "get_volumetric_solar_irradiance_map"),
    (GPU + "volumetric", "get_cumulative_volumetric_solar_irradiance"),
    (GPU + "volumetric", "get_volumetric_solar_irradiance_using_epw"),
    (GPU + "volumetric", "get_global_solar_irradiance_using_epw"),
]
IDS = [f"{m.split('.')[1]}.{m.rsplit('.', 1)[1]}.{f}" for m, f in ENTRIES]
SRC = Path(__file__).resolve().parents[1] / "src"


def _const(func):
    return "_" + func.upper() + "_KWARGS"


def _module_tree(mod):
    return ast.parse(SRC.joinpath(*mod.split(".")).with_suffix(".py").read_text(encoding="utf-8"))


def _const_value(mod, func):
    """Read the frozenset literal from source (no import: GPU needs taichi)."""
    for node in _module_tree(mod).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == _const(func)):
            call = node.value
            assert isinstance(call, ast.Call) and call.func.id == "frozenset"
            return set(ast.literal_eval(call.args[0]))
    raise AssertionError(f"{mod}.{_const(func)} missing")


def _msgs(records):
    return [str(w.message) for w in records if "unknown keyword argument" in str(w.message)]


@pytest.mark.parametrize("mod,func", ENTRIES, ids=IDS)
def test_known_set_matches_forwarding_chain(mod, func):
    keys, opaque, unresolved = harvest(mod, func)
    assert opaque == [], "kwargs used in a way the harvest cannot follow; review ADR 0043"
    assert unresolved == []
    assert _const_value(mod, func) == keys


@pytest.mark.parametrize("mod,func", ENTRIES, ids=IDS)
def test_check_runs_before_kwargs_are_touched(mod, func):
    fn = next(n for n in _module_tree(mod).body if isinstance(n, ast.FunctionDef) and n.name == func)
    body = fn.body[1:] if isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) else fn.body
    first = body[0]
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call)
    call = first.value
    assert call.func.id == "warn_unknown_kwargs"
    assert call.args[0].value == func
    assert call.args[1].id == fn.args.kwarg.arg
    assert call.args[2].id == _const(func)


def test_cpu_direct_typo_warns_once_with_hint():
    from voxcity.simulator.solar.radiation import get_direct_solar_irradiance_map
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        get_direct_solar_irradiance_map(_city(), 180, 30.0, 800.0, view_point_heigth=1.5)
    msgs = _msgs(rec)
    assert msgs == ["get_direct_solar_irradiance_map() got an unknown keyword argument "
                    "'view_point_heigth'; it is ignored. Did you mean 'view_point_height'?"]
    w = next(w for w in rec if "unknown keyword" in str(w.message))
    assert w.category is UserWarning
    assert Path(w.filename).name == Path(__file__).name  # points at the caller


def test_cpu_known_keys_and_internal_forwarding_are_silent():
    from voxcity.simulator.solar import radiation
    city = _city()
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        a = radiation.get_global_solar_irradiance_map(
            city, 180, 30.0, 800.0, 50.0, N_azimuth=8, N_elevation=4,
            tree_k=0.6, view_point_height=1.5, show_plot=False)
    assert _msgs(rec) == []
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        b = radiation.get_global_solar_irradiance_map(
            city, 180, 30.0, 800.0, 50.0, N_azimuth=8, N_elevation=4,
            tree_k=0.6, view_point_height=1.5, show_plot=False, not_an_option=1)
    np.testing.assert_array_equal(a, b)  # warning only; result unchanged


def test_cpu_cumulative_forwarding_is_silent_and_typo_warns():
    from voxcity.simulator.solar import temporal
    city, df = _cum_city(), _df()
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        temporal.get_cumulative_global_solar_irradiance(
            city, df, 139.7, 35.68, 9, start_time="06-01 00:00:00",
            end_time="06-01 23:00:00", show_plot=False, **_KW)
    assert _msgs(rec) == []
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        temporal.get_cumulative_global_solar_irradiance(
            city, df, 139.7, 35.68, 9, start_time="06-01 00:00:00",
            end_tme="06-01 23:00:00", show_plot=False, **_KW)
    assert _msgs(rec) == ["get_cumulative_global_solar_irradiance() got an unknown keyword "
                          "argument 'end_tme'; it is ignored. Did you mean 'end_time'?"]


@pytest.mark.gpu
def test_gpu_ground_typo_warns_and_internal_forwarding_is_silent():
    pytest.importorskip("taichi")
    ground = importlib.import_module(GPU + "ground")
    city = _city()
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        ground.get_global_solar_irradiance_map(city, 180, 30.0, 800.0, 50.0,
                                               N_azimuth=8, N_elevation=4)
    assert _msgs(rec) == []
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        ground.get_direct_solar_irradiance_map(city, 180, 30.0, 800.0, tree_kk=0.6)
    assert _msgs(rec) == ["get_direct_solar_irradiance_map() got an unknown keyword argument "
                          "'tree_kk'; it is ignored. Did you mean 'tree_k'?"]
