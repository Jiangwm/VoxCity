"""Guard the vectorized cell-polygon construction in buildings_precise (ADR 0004).

_build_cell_polygons must reproduce create_cell_polygon bit for bit, and
the full precise rasterization must give identical grids whether the cells
come from the vectorized helper or the original per-cell constructor.
"""
import geopandas as gpd
import numpy as np
import pytest
import shapely
from shapely.geometry import Polygon

from voxcity.geoprocessor.raster import buildings_precise as bp
from voxcity.geoprocessor.raster.core import compute_grid_geometry, create_cell_polygon


def _reference_cells(cell_keys, origin, adjusted_meshsize, u_vec, v_vec):
    cells, areas, bounds = [], [], []
    for (i, j) in cell_keys:
        cell = create_cell_polygon(origin, i, j, adjusted_meshsize, u_vec, v_vec)
        if not cell.is_valid:
            cell = cell.buffer(0)
        cells.append(cell)
        areas.append(cell.area)
        bounds.append(cell.bounds)
    return np.array(cells, dtype=object), areas, bounds


def _rect(rotation_deg, lon0=139.70, lat0=35.68, w=0.004, h=0.003):
    t = np.deg2rad(rotation_deg)
    rot = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    base = np.array([[0, 0], [w, 0], [w, h], [0, h]]) @ rot.T
    return [(lon0 + x, lat0 + y) for x, y in base]


@pytest.mark.parametrize("rotation", [0.0, 17.0, 45.0, -30.0])
def test_cells_match_create_cell_polygon_bit_for_bit(rotation):
    geom = compute_grid_geometry(_rect(rotation), 5.0)
    ni, nj = (int(x) for x in geom["grid_size"])
    rng = np.random.default_rng(1)
    keys = [(int(i), int(j)) for i, j in zip(rng.integers(0, ni, 300), rng.integers(0, nj, 300))]
    args = (geom["origin"], geom["adj_mesh"], geom["u_vec"], geom["v_vec"])
    cells, areas, bounds = bp._build_cell_polygons(keys, *args)
    ref_cells, ref_areas, ref_bounds = _reference_cells(keys, *args)
    assert len(cells) == len(keys)
    np.testing.assert_array_equal(shapely.get_coordinates(cells), shapely.get_coordinates(ref_cells))
    assert areas == ref_areas
    assert bounds == [tuple(b) for b in ref_bounds]
    assert all(isinstance(a, float) for a in areas)


def test_empty_cell_list():
    cells, areas, bounds = bp._build_cell_polygons(
        [], np.zeros(2), (1.0, 1.0), np.array([1.0, 0.0]), np.array([0.0, 1.0]))
    assert len(cells) == 0 and areas == [] and bounds == []


def _scene(rect, n=150, seed=0):
    rng = np.random.default_rng(seed)
    xs = [p[0] for p in rect]
    ys = [p[1] for p in rect]
    polys, heights = [], []
    for _ in range(n):
        x = rng.uniform(min(xs), max(xs))
        y = rng.uniform(min(ys), max(ys))
        d = rng.uniform(0.00005, 0.0003)
        polys.append(Polygon([(x, y), (x + d, y), (x + d, y + d * 0.7), (x, y + d * 0.7)]))
        heights.append(float(rng.choice([0.0, np.nan, rng.uniform(3, 80)], p=[0.05, 0.05, 0.9])))
    return gpd.GeoDataFrame(
        {"height": heights, "min_height": rng.uniform(0, 2, n), "id": np.arange(n),
         "is_inner": rng.random(n) < 0.05},
        geometry=polys, crs="EPSG:4326")


@pytest.mark.parametrize("rotation", [0.0, 23.0])
@pytest.mark.parametrize("complement_height", [None, 10.0])
def test_precise_rasterization_unchanged(monkeypatch, rotation, complement_height):
    rect = _rect(rotation)
    gdf = _scene(rect, seed=int(rotation) + 5)
    geom = compute_grid_geometry(rect, 5.0)
    args = (gdf, geom["grid_size"], geom["adj_mesh"], geom["origin"],
            geom["u_vec"], geom["v_vec"], complement_height)
    new = bp._process_with_geometry_intersection(*args)
    monkeypatch.setattr(bp, "_build_cell_polygons", _reference_cells)
    old = bp._process_with_geometry_intersection(*args)
    np.testing.assert_array_equal(new[0], old[0])
    np.testing.assert_array_equal(new[2], old[2])
    # repr: NaN heights compare unequal under ==, but must still match.
    assert repr(new[1].tolist()) == repr(old[1].tolist())
    assert (np.nan_to_num(new[0]) > 0).any()
