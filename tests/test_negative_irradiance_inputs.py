"""V42 (ADR 0041): negative DNI/DHI passed to the solar APIs is clamped to 0
with a warning (same policy as EPW files, ADR 0031); daytime results unchanged."""
import logging

import matplotlib
matplotlib.use("Agg")
import numpy as np  # noqa: E402
import pytest  # noqa: E402

from tests.test_sun_below_horizon import _city  # noqa: E402
from voxcity.utils.weather.epw import clamp_negative_irradiance  # noqa: E402


@pytest.fixture
def voxlog():
    records = []

    class H(logging.Handler):
        def emit(self, record):
            records.append(record.getMessage())

    lg = logging.getLogger("voxcity")
    h = H(level=logging.WARNING)
    lg.addHandler(h)
    yield records
    lg.removeHandler(h)


def _neg_msgs(log):
    return [m for m in log if "is negative; using 0" in m]


def test_helper_contract(voxlog):
    assert clamp_negative_irradiance(800.0, "dni") == 800.0
    assert clamp_negative_irradiance(0.0, "dni") == 0.0
    assert clamp_negative_irradiance(None, "dni") is None
    assert np.isnan(clamp_negative_irradiance(np.nan, "dni"))
    arr = np.array([1.0, 2.0])
    assert clamp_negative_irradiance(arr, "dni") is arr
    assert _neg_msgs(voxlog) == []
    assert clamp_negative_irradiance(-5.0, "dni") == 0.0
    np.testing.assert_array_equal(clamp_negative_irradiance(np.array([-1.0, 3.0]), "dhi"), [0.0, 3.0])
    assert len(_neg_msgs(voxlog)) == 2


def _arr(x):
    return np.asarray(x, float)


def test_cpu_ground_maps(voxlog):
    from voxcity.simulator.solar import radiation as r
    city = _city()
    d = _arr(r.get_direct_solar_irradiance_map(city, 180, 30.0, -800.0))
    zero = _arr(r.get_direct_solar_irradiance_map(city, 180, 30.0, 0.0))
    np.testing.assert_array_equal(d, zero)
    f = _arr(r.get_diffuse_solar_irradiance_map(city, -50.0, N_azimuth=8, N_elevation=4))
    assert (f[~np.isnan(f)] == 0.0).all()
    g = _arr(r.get_global_solar_irradiance_map(city, 180, 30.0, -800.0, -50.0, N_azimuth=8, N_elevation=4))
    assert (g[~np.isnan(g)] == 0.0).all()
    assert any("direct_normal_irradiance=-800.0" in m for m in _neg_msgs(voxlog))
    assert any("diffuse_irradiance=-50.0" in m for m in _neg_msgs(voxlog))


def test_cpu_daytime_unchanged_and_silent(voxlog):
    from voxcity.simulator.solar import radiation as r
    a = _arr(r.get_direct_solar_irradiance_map(_city(), 180, 30.0, 800.0))
    assert np.nanmax(a) == pytest.approx(800.0 * np.sin(np.deg2rad(30.0)))
    assert _neg_msgs(voxlog) == []


def test_cpu_building_faces(voxlog):
    from voxcity.simulator.solar import radiation as r
    from voxcity.simulator.visibility import view
    city = _city()
    mesh = view.get_surface_view_factor(city, N_azimuth=12, N_elevation=4)
    neg = r.get_building_solar_irradiance(city, mesh, 180, 30.0, -800.0, -100.0)
    zero = r.get_building_solar_irradiance(city, mesh, 180, 30.0, 0.0, 0.0)
    for key in ("direct", "diffuse", "global"):
        np.testing.assert_array_equal(_arr(neg.metadata[key]), _arr(zero.metadata[key]))
    assert len(_neg_msgs(voxlog)) == 2


@pytest.mark.gpu
def test_gpu_ground_maps(voxlog):
    from voxcity.simulator_gpu.solar.integration import ground
    city = _city()
    d = _arr(ground.get_direct_solar_irradiance_map(city, 180, 30.0, -800.0))
    assert (d[~np.isnan(d)] == 0.0).all()
    f = _arr(ground.get_diffuse_solar_irradiance_map(city, -50.0))
    assert (f[~np.isnan(f)] == 0.0).all()
    g = _arr(ground.get_global_solar_irradiance_map(city, 180, 30.0, -800.0, -50.0))
    assert (g[~np.isnan(g)] == 0.0).all()
    day = _arr(ground.get_direct_solar_irradiance_map(city, 180, 30.0, 800.0))
    assert np.nanmax(day) > 0
    assert len(_neg_msgs(voxlog)) >= 4


@pytest.mark.gpu
@pytest.mark.parametrize("modname,fname", [
    ("voxcity.simulator_gpu.solar.integration.building", "get_building_solar_irradiance"),
    ("voxcity.simulator_gpu.solar.integration.volumetric", "get_volumetric_solar_irradiance_map"),
])
def test_gpu_building_and_volumetric_clamp_before_any_work(voxlog, modname, fname):
    import importlib
    import inspect
    pytest.importorskip("taichi")
    fn = getattr(importlib.import_module(modname), fname)
    params = inspect.signature(fn).parameters
    kwargs = {k: 1.0 for k in ("azimuth_degrees_ori", "elevation_degrees") if k in params}
    try:
        fn(None, direct_normal_irradiance=-800.0, diffuse_irradiance=-10.0, **kwargs)
    except Exception:
        pass  # voxcity=None fails after the up-front clamp
    msgs = _neg_msgs(voxlog)
    assert any("direct_normal_irradiance=-800.0" in m for m in msgs)
    assert any("diffuse_irradiance=-10.0" in m for m in msgs)
