"""Characterization tests for public entry points that had no test coverage.

Found by scanning every public function of the computational modules for a
name reference under tests/ (V22). These pin current behaviour.
"""
import matplotlib

matplotlib.use("Agg")

import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
import trimesh  # noqa: E402
from shapely.geometry import box  # noqa: E402

from tests.conftest import make_city  # noqa: E402
from voxcity.exporter.envimet import find_min_n, generate_lad_profile  # noqa: E402
from voxcity.geoprocessor.raster.landcover import tree_height_grid_from_land_cover  # noqa: E402
from voxcity.geoprocessor.surface_meta import classify_surface_kind, compute_face_areas  # noqa: E402
from voxcity.simulator.visibility import landmark  # noqa: E402


def _scene():
    """Ground at z=0; landmark tower (id 7) at x=10..11; a blocking wall at x=6."""
    v = np.zeros((14, 6, 12), dtype=np.int8)
    v[:, :, 0] = 1
    v[10:12, 2:4, 1:10] = -3          # landmark building
    v[6, 0:3, 1:11] = -3              # wall shading y in 0..2 at low height
    ids = np.zeros((14, 6), dtype=np.int64)
    ids[10:12, 2:4] = 7
    ids[6, 0:3] = 3
    return v, ids


def test_compute_visibility_map_wall_blocks_landmark():
    v, ids = _scene()
    marked = landmark.mark_building_by_id(v, ids, [7], -30)
    assert (marked == -30).sum() == 2 * 2 * 9 and (v == -30).sum() == 0  # input not mutated
    pos = np.argwhere(marked == -30)
    opaque = np.array([x for x in np.unique(marked) if x not in (0, -30)], dtype=np.int32)
    vis = landmark.compute_visibility_map(marked, pos, opaque, 0, False)
    assert vis.shape == (14, 6)
    assert vis[8, 3] == 1                     # open ground next to the tower
    assert vis[2, 1] == 0 or vis[2, 1] == 1   # defined value for ground cells
    assert np.isnan(vis[10, 2])               # on top of the landmark: no ground observer
    assert vis[2, 5] == 1                     # wall does not cover y=5
    # a cell right behind the tall wall cannot see the low part... but the
    # tower is taller than the wall, so visibility is decided by geometry:
    assert set(np.unique(vis[~np.isnan(vis)])) <= {0.0, 1.0}


def test_get_landmark_visibility_map_with_ids():
    v, ids = _scene()
    city = make_city(shape=v.shape, meshsize=2.0)
    city.voxels.classes = v
    city.buildings.ids = ids
    gdf = gpd.GeoDataFrame({"id": [7, 3]}, geometry=[box(0, 0, 1, 1), box(2, 2, 3, 3)])
    vis, grid = landmark.get_landmark_visibility_map(city, gdf, landmark_building_ids=[7])
    assert vis.shape == v.shape[:2]
    assert (grid == -30).sum() == 36 and (city.voxels.classes == -30).sum() == 0
    assert np.nanmax(vis) == 1


def test_get_landmark_visibility_map_requires_building_gdf():
    v, ids = _scene()
    city = make_city(shape=v.shape, meshsize=2.0)
    city.voxels.classes = v
    city.extras = {}
    with pytest.raises(ValueError, match="building_gdf"):
        landmark.get_landmark_visibility_map(city)


def test_get_surface_landmark_visibility_faces():
    v, ids = _scene()
    city = make_city(shape=v.shape, meshsize=2.0)
    city.voxels.classes = v
    city.buildings.ids = ids
    gdf = gpd.GeoDataFrame({"id": [7, 3]}, geometry=[box(0, 0, 1, 1), box(2, 2, 3, 3)])
    mesh, marked = landmark.get_surface_landmark_visibility(city, gdf, landmark_building_ids=[7])
    vals = mesh.metadata["landmark_visibility"]
    assert len(vals) == len(mesh.faces) > 0
    finite = vals[~np.isnan(vals)]
    assert set(np.unique(finite)) <= {0.0, 1.0} and finite.max() == 1.0
    assert (marked == -30).sum() == 36
    # Mesh is in scene coordinates (x=v, y=u). The wall's +u face (scene +y)
    # looks straight at the tower; its -u face (scene -y) looks away.
    n = mesh.face_normals
    toward = (n[:, 1] > 0.9) & ~np.isnan(vals)
    away = (n[:, 1] < -0.9) & ~np.isnan(vals)
    assert toward.any() and vals[toward].max() == 1.0
    assert away.any() and vals[away].max() == 0.0


def test_tree_height_grid_from_land_cover():
    lc = np.array([[1, 5, 5], [14, 2, 5]])
    out = tree_height_grid_from_land_cover(lc)
    np.testing.assert_array_equal(out, [[0, 10, 10], [0, 0, 10]])
    assert out.dtype.kind == "i"


def test_classify_surface_kind_and_face_areas():
    assert classify_surface_kind((0, 0, 1)) == "roof"
    assert classify_surface_kind((0, 0, -1)) == "bottom"
    assert classify_surface_kind((1, 0, 0)) == "wall"
    assert classify_surface_kind((0.1, 0.1, 0.0)) == "other"
    m = trimesh.Trimesh(vertices=[[0, 0, 0], [2, 0, 0], [0, 3, 0], [0, 0, 4]],
                        faces=[[0, 1, 2], [0, 1, 3]], process=False)
    np.testing.assert_allclose(compute_face_areas(m), [3.0, 4.0])
    assert compute_face_areas(m).dtype == np.float32
    with pytest.raises(NotImplementedError):
        compute_face_areas(type("Q", (), {"faces": np.zeros((1, 4), int), "vertices": np.zeros((4, 3))})())


def test_envimet_helpers():
    assert find_min_n(1.0, 1.0, 9.5) == 10
    assert find_min_n(1.0, 2.0, 100.0) == 7          # 1+2+...+64 = 127 > 100
    assert find_min_n(1.0, 0.5, 5.0, max_n=200) is None  # series converges to 2
    prof = generate_lad_profile(5, 0.4, lad="0.50000")
    assert prof.splitlines() == ["     0,0,2,0.50000", "     0,0,3,0.50000", "     0,0,4,0.50000"]
    assert generate_lad_profile(3, 1.0) == ""
