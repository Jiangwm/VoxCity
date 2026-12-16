"""Sun at or below the horizon gives no direct irradiance, never negative (ADR 0028)."""
import matplotlib

matplotlib.use("Agg")

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from tests.conftest import make_city  # noqa: E402
from tests.test_untested_entry_points import _scene  # noqa: E402


def _city():
    v, ids = _scene()
    city = make_city(shape=v.shape, meshsize=2.0)
    city.voxels.classes = v
    city.buildings.ids = ids
    city.extras = dict(city.extras or {})
    city.extras["rotation_angle"] = 0
    return city


@pytest.mark.parametrize("elev", [-5.0, -60.0, 0.0])
def test_cpu_ground_direct_map_is_zero_below_horizon(elev):
    from voxcity.simulator.solar import radiation

    city = _city()
    a = np.asarray(radiation.get_direct_solar_irradiance_map(city, 180, elev, 800.0), float)
    ref = np.asarray(radiation.get_direct_solar_irradiance_map(city, 180, 30.0, 800.0), float)
    np.testing.assert_array_equal(np.isnan(a), np.isnan(ref))  # same NaN mask as daytime
    assert (a[~np.isnan(a)] == 0.0).all()


def test_cpu_global_map_below_horizon_is_diffuse_only():
    from voxcity.simulator.solar import radiation

    city = _city()
    g = np.asarray(radiation.get_global_solar_irradiance_map(city, 180, -5.0, 800.0, 50.0), float)
    d = np.asarray(radiation.get_diffuse_solar_irradiance_map(city, 50.0), float)
    np.testing.assert_allclose(g, d, equal_nan=True)


def test_cpu_daytime_direct_map_unchanged():
    from voxcity.simulator.solar import radiation

    a = np.asarray(radiation.get_direct_solar_irradiance_map(_city(), 180, 30.0, 800.0), float)
    assert np.nanmax(a) == pytest.approx(800.0 * np.sin(np.deg2rad(30.0)))
    assert (a[~np.isnan(a)] >= 0).all()


def test_cpu_building_faces_get_no_direct_below_horizon():
    from voxcity.simulator.solar import radiation
    from voxcity.simulator.visibility import view

    city = _city()
    mesh = view.get_surface_view_factor(city, N_azimuth=12, N_elevation=4)
    night = radiation.get_building_solar_irradiance(city, mesh, 180, -5.0, 800.0, 100.0)
    day = radiation.get_building_solar_irradiance(city, mesh, 180, 30.0, 800.0, 100.0)
    dn = np.asarray(night.metadata["direct"], float)
    assert (dn[~np.isnan(dn)] == 0.0).all()
    np.testing.assert_array_equal(np.isnan(dn), np.isnan(np.asarray(day.metadata["direct"], float)))
    np.testing.assert_allclose(night.metadata["global"], night.metadata["diffuse"], equal_nan=True)
    assert np.nanmax(day.metadata["direct"]) > 0


@pytest.mark.gpu
def test_gpu_ground_direct_map_is_zero_below_horizon():
    from voxcity.simulator_gpu.solar.integration import ground

    b = np.asarray(ground.get_direct_solar_irradiance_map(_city(), 180, -5.0, 800.0), float)
    assert (b[~np.isnan(b)] == 0.0).all()
