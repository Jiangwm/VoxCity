"""V38 (ADR 0037): GPU visibility wrappers keep their documented promises.

* obj_export=True writes the same OBJ files the CPU versions write
  (view index, sky view factor, landmark visibility + marked voxels).
* get_landmark_visibility_map(show_plot=False) no longer raises
  "got multiple values for keyword argument 'show_plot'".
"""
import os
import warnings

import matplotlib
import numpy as np
import pytest

from tests.conftest import make_city

matplotlib.use("Agg")
pytestmark = pytest.mark.gpu


@pytest.fixture(scope="module")
def gpu():
    pytest.importorskip("taichi")
    import voxcity.simulator_gpu.visibility.integration as mod
    return mod


@pytest.fixture
def city():
    c = make_city(shape=(14, 6, 12), meshsize=2.0)
    c.voxels.classes[:, :, 0] = 1
    c.voxels.classes[10:12, 2:4, 1:10] = -3
    c.buildings.ids[10:12, 2:4] = 7
    c.voxels.classes[3:5, 1:3, 1:4] = -2
    return c


def _no_unknown(rec):
    return not [w for w in rec if "unknown keyword" in str(w.message)]


def _objs(path):
    return sorted(f for f in os.listdir(path) if f.endswith(".obj"))


def test_view_index_obj_export_matches_cpu_file_names(gpu, city, tmp_path):
    from voxcity.simulator.visibility.view import get_view_index as cpu_vi
    g_dir, c_dir = tmp_path / "g", tmp_path / "c"
    kw = dict(mode="green", N_azimuth=8, N_elevation=2, obj_export=True)
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        vi = gpu.get_view_index(city, show_plot=False, output_directory=str(g_dir), **kw)
    assert _no_unknown(rec)
    cpu_vi(city, output_directory=str(c_dir), **kw)
    assert _objs(g_dir) == _objs(c_dir) == ["view_index.obj"]
    assert os.path.getsize(g_dir / "view_index.obj") > 0
    assert vi.shape == city.voxels.classes.shape[:2]


def test_svf_obj_export_default_name_and_custom_name(gpu, city, tmp_path):
    gpu.get_sky_view_factor_map(city, N_azimuth=8, N_elevation=2, obj_export=True,
                                output_directory=str(tmp_path / "a"))
    assert _objs(tmp_path / "a") == ["sky_view_factor.obj"]
    gpu.get_sky_view_factor_map(city, N_azimuth=8, N_elevation=2, obj_export=True,
                                output_directory=str(tmp_path / "b"), output_file_name="svf_x")
    assert _objs(tmp_path / "b") == ["svf_x.obj"]


def test_no_export_by_default(gpu, city, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    gpu.get_sky_view_factor_map(city, N_azimuth=8, N_elevation=2)
    gpu.get_view_index(city, mode="sky", N_azimuth=8, N_elevation=2, show_plot=False)
    assert not (tmp_path / "output").exists()


def test_landmark_show_plot_false_and_obj_export(gpu, city, tmp_path):
    from voxcity.simulator.visibility.landmark import get_landmark_visibility_map as cpu_lm
    g_dir, c_dir = tmp_path / "g", tmp_path / "c"
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        vis, marked = gpu.get_landmark_visibility_map(
            city, landmark_building_ids=[7], show_plot=False,
            obj_export=True, output_directory=str(g_dir))
    assert _no_unknown(rec)
    cpu_lm(city, building_gdf=_dummy_gdf(), landmark_building_ids=[7],
           obj_export=True, output_directory=str(c_dir))
    assert _objs(g_dir) == _objs(c_dir) == ["landmark_visibility.obj", "voxcity_landmark_visibility.obj"]
    assert np.isfinite(vis).any()
    assert (marked == -30).any()


def test_landmark_default_show_plot_unchanged(gpu, city):
    out = gpu.get_landmark_visibility_map(city, landmark_building_ids=[7])
    assert isinstance(out, tuple) and out[0].shape == city.voxels.classes.shape[:2]


def _dummy_gdf():
    import geopandas as gpd
    from shapely.geometry import box
    return gpd.GeoDataFrame({"id": [7]}, geometry=[box(0, 0, 1, 1)], crs="EPSG:4326")
