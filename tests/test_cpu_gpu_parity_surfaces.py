"""CPU and GPU surface simulators must agree on the scene-vs-uv coordinate frame.

V22 found the CPU surface landmark path tracing rays from scene coordinates
(x=v, y=u) as if they were uv indices. These parity tests run both variants
on an asymmetric scene so any future frame mismatch on either side shows up.
"""
import matplotlib

matplotlib.use("Agg")

import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from shapely.geometry import box  # noqa: E402

from tests.conftest import make_city  # noqa: E402
from tests.test_untested_entry_points import _scene  # noqa: E402

pytestmark = pytest.mark.gpu


def _city(pad=0):
    v, ids = _scene()
    if pad:
        v = np.pad(v, ((pad, pad), (pad, pad), (0, 0)))
        v[:, :, 0] = 1
        ids = np.pad(ids, pad)
    city = make_city(shape=v.shape, meshsize=2.0)
    city.voxels.classes = v
    city.buildings.ids = ids
    return city


GDF = gpd.GeoDataFrame({"id": [7, 3]}, geometry=[box(0, 0, 1, 1), box(2, 2, 3, 3)])


def test_surface_landmark_visibility_cpu_matches_gpu_exactly():
    from voxcity.simulator.visibility import landmark as cpu
    from voxcity.simulator_gpu.visibility import integration as gpu

    city = _city()
    m_cpu, _ = cpu.get_surface_landmark_visibility(city, GDF, landmark_building_ids=[7])
    res = gpu.get_surface_landmark_visibility(city, GDF, landmark_building_ids=[7])
    m_gpu = res[0] if isinstance(res, tuple) else res
    np.testing.assert_allclose(m_cpu.triangles_center, m_gpu.triangles_center)
    a = m_cpu.metadata["landmark_visibility"]
    b = np.asarray(m_gpu.metadata["landmark_visibility"], dtype=float)
    np.testing.assert_array_equal(np.isnan(a), np.isnan(b))
    np.testing.assert_array_equal(a[~np.isnan(a)], b[~np.isnan(b)])
    assert np.nansum(a) > 0


def test_surface_view_factor_cpu_tracks_gpu_and_not_swapped_frame(monkeypatch):
    from voxcity.simulator.visibility import view as cpu
    from voxcity.simulator_gpu.visibility import integration as gpu

    city = _city(pad=6)
    kw = dict(target_values=(0,), inclusion_mode=False, N_azimuth=36, N_elevation=9)
    a = np.asarray(cpu.get_surface_view_factor(city, **kw).metadata["view_factor_values"], float)
    b = np.asarray(gpu.get_surface_view_factor(city, **kw).metadata["view_factor_values"], float)
    assert a.shape == b.shape
    np.testing.assert_array_equal(np.isnan(a), np.isnan(b))
    d = np.nanmedian(np.abs(a - b))
    # Same frame with a deliberate u/v swap: should be clearly worse.
    monkeypatch.setattr(cpu, "scene_points_to_uv_domain", lambda p: np.asarray(p).copy())
    monkeypatch.setattr(cpu, "scene_vectors_to_uv_domain", lambda p: np.asarray(p).copy())
    s = np.asarray(cpu.get_surface_view_factor(city, **kw).metadata["view_factor_values"], float)
    d_swapped = np.nanmedian(np.abs(s - b))
    assert d < 0.03
    assert d_swapped > 2 * d


@pytest.mark.parametrize("roofs", [False, True])
def test_ground_landmark_visibility_cpu_matches_gpu(roofs):
    """No observer may stand inside the landmark itself (ADR 0024)."""
    from voxcity.simulator.visibility import landmark as cpu
    from voxcity.simulator_gpu.visibility import integration as gpu

    city = _city()
    a = cpu.get_landmark_visibility_map(city, GDF, landmark_building_ids=[7], include_building_roofs=roofs)[0]
    res = gpu.get_landmark_visibility_map(city, GDF, landmark_building_ids=[7], include_building_roofs=roofs)
    b = np.asarray(res[0] if isinstance(res, tuple) else res, dtype=float)
    np.testing.assert_array_equal(np.isnan(a), np.isnan(b))
    np.testing.assert_array_equal(a[~np.isnan(a)], b[~np.isnan(b)])
    assert np.isnan(b[10:12, 2:4]).all() if not roofs else True


@pytest.mark.parametrize("azimuth", [45.0, 135.0])
def test_ground_direct_solar_shadows_cpu_match_gpu(azimuth):
    """Shadow footprints agree cell for cell (same u=north, v=east frame).

    Known, documented divergences (ADR 0026): the GPU map also evaluates
    rooftops when include_building_roofs=False, and its ray marcher can differ
    from the CPU DDA in a few tie cells at some azimuths. Compare cells that
    both report.
    """
    from voxcity.simulator.solar import radiation as cpu
    from voxcity.simulator_gpu.solar.integration import ground as gpu

    city = _city(pad=6)
    city.extras = dict(city.extras or {})
    city.extras["rotation_angle"] = 0
    a = np.asarray(cpu.get_direct_solar_irradiance_map(city, azimuth, 30, 800.0), float)
    b = np.asarray(gpu.get_direct_solar_irradiance_map(city, azimuth, 30, 800.0), float)
    both = ~np.isnan(a) & ~np.isnan(b)
    assert both.sum() > 300
    assert ((a < 1) == (b < 1))[both].all()
    assert (a < 1)[both].sum() > 20
    # Same evaluated cells: rooftops are NaN on both sides (ADR 0029).
    np.testing.assert_array_equal(np.isnan(a), np.isnan(b))


def _city_with_water_and_tree():
    city = _city(pad=4)
    v = city.voxels.classes.copy()
    v[0:3, 0:4, 0] = 9          # water strip
    v[5, 12, 1:4] = -2          # tree on ground
    city.voxels.classes = v
    return city


@pytest.mark.parametrize("azimuth", [135.0, 250.0])
def test_ground_direct_solar_nan_mask_cpu_matches_gpu(azimuth):
    from voxcity.simulator.solar import radiation as cpu
    from voxcity.simulator_gpu.solar.integration import ground as gpu

    city = _city_with_water_and_tree()
    city.extras = dict(city.extras or {})
    city.extras["rotation_angle"] = 0
    a = np.asarray(cpu.get_direct_solar_irradiance_map(city, azimuth, 30, 800.0), float)
    b = np.asarray(gpu.get_direct_solar_irradiance_map(city, azimuth, 30, 800.0), float)
    np.testing.assert_array_equal(np.isnan(a), np.isnan(b))
    assert np.isnan(b[0:3, 0:4]).all()           # water
    assert np.isnan(b[14:16, 6:8]).all()          # landmark tower roof (pad 4)


def test_gpu_ground_direct_solar_roofs_evaluated_when_requested():
    from voxcity.simulator_gpu.solar.integration import ground as gpu

    city = _city(pad=4)
    city.extras = dict(city.extras or {})
    city.extras["rotation_angle"] = 0
    b = np.asarray(gpu.get_direct_solar_irradiance_map(city, 135.0, 30, 800.0, include_building_roofs=True), float)
    assert not np.isnan(b[14:16, 6:8]).any()


def test_cpu_ground_observer_valid_mask_matches_cpu_kernel_nan_mask():
    from voxcity.simulator.solar import radiation as cpu
    from voxcity.simulator_gpu.solar.integration.ground import _cpu_ground_observer_valid

    city = _city_with_water_and_tree()
    city.extras = dict(city.extras or {})
    city.extras["rotation_angle"] = 0
    a = np.asarray(cpu.get_direct_solar_irradiance_map(city, 135.0, 30, 800.0), float)
    np.testing.assert_array_equal(_cpu_ground_observer_valid(city.voxels.classes), ~np.isnan(a))
