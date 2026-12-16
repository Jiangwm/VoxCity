"""Guard the GeoJSON-mapping cache in _process_with_rasterio (ADR 0009).

_legacy_process_with_rasterio is the verbatim pre-change implementation.
The optimized version must give identical grids while converting each
valid regular building to GeoJSON only once (instead of once per pass).
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from affine import Affine
from rasterio import features
from shapely.geometry import Polygon, box, mapping

from voxcity.geoprocessor.raster import buildings as bmod
from voxcity.geoprocessor.raster.core import compute_grid_geometry
from voxcity.utils.orientation import from_rasterio_layout


def _legacy_process_with_rasterio(filtered_gdf, grid_size, adjusted_meshsize, origin, u_vec, v_vec, rectangle_vertices, complement_height):
    # Build a rasterio Affine that maps (col=u_axis, row=v_axis) → (lon, lat).
    # Works for both axis-aligned and rotated rectangles.
    du, dv = adjusted_meshsize[0], adjusted_meshsize[1]
    transform = Affine(du * u_vec[0], dv * v_vec[0], float(origin[0]),
                       du * u_vec[1], dv * v_vec[1], float(origin[1]))

    filtered_gdf = filtered_gdf.copy()
    if complement_height is not None:
        mask = (filtered_gdf['height'] == 0) | (filtered_gdf['height'].isna())
        filtered_gdf.loc[mask, 'height'] = complement_height

    # Preserve existing min_height values; only set default for missing/NaN
    if 'min_height' not in filtered_gdf.columns:
        filtered_gdf['min_height'] = 0
    else:
        filtered_gdf['min_height'] = filtered_gdf['min_height'].fillna(0)
    if 'is_inner' not in filtered_gdf.columns:
        filtered_gdf['is_inner'] = False
    else:
        try:
            filtered_gdf['is_inner'] = filtered_gdf['is_inner'].fillna(False).astype(bool)
        except (ValueError, TypeError):
            filtered_gdf['is_inner'] = False
    if 'id' not in filtered_gdf.columns:
        filtered_gdf['id'] = range(len(filtered_gdf))

    regular_buildings = filtered_gdf[~filtered_gdf['is_inner']].copy()
    regular_buildings = regular_buildings.sort_values('height', ascending=True, na_position='first')

    height_raster = np.zeros((grid_size[1], grid_size[0]), dtype=np.float64)
    id_raster = np.zeros((grid_size[1], grid_size[0]), dtype=np.float64)

    if len(regular_buildings) > 0:
        valid_buildings = regular_buildings[regular_buildings.geometry.is_valid].copy()
        if len(valid_buildings) > 0:
            height_shapes = [(mapping(geom), height) for geom, height in 
                           zip(valid_buildings.geometry, valid_buildings['height']) 
                           if pd.notna(height) and height > 0]
            if height_shapes:
                height_raster = features.rasterize(
                    height_shapes,
                    out_shape=(grid_size[1], grid_size[0]),
                    transform=transform,
                    fill=0,
                    dtype=np.float64
                )
            id_shapes = [(mapping(geom), id_val) for geom, id_val in 
                        zip(valid_buildings.geometry, valid_buildings['id'])]
            if id_shapes:
                id_raster = features.rasterize(
                    id_shapes,
                    out_shape=(grid_size[1], grid_size[0]),
                    transform=transform,
                    fill=0,
                    dtype=np.float64
                )

    inner_buildings = filtered_gdf[filtered_gdf['is_inner']].copy()
    if len(inner_buildings) > 0:
        inner_shapes = [(mapping(geom), 1) for geom in inner_buildings.geometry if geom.is_valid]
        if inner_shapes:
            inner_mask = features.rasterize(
                inner_shapes,
                out_shape=(grid_size[1], grid_size[0]),
                transform=transform,
                fill=0,
                dtype=np.uint8
            )
            height_raster[inner_mask > 0] = 0
            id_raster[inner_mask > 0] = 0

    building_min_height_grid = np.empty(grid_size, dtype=object)
    min_heights_raster = np.zeros((grid_size[1], grid_size[0]), dtype=np.float64)
    if len(regular_buildings) > 0:
        valid_buildings = regular_buildings[regular_buildings.geometry.is_valid].copy()
        if len(valid_buildings) > 0:
            min_height_shapes = [(mapping(geom), min_h) for geom, min_h in 
                               zip(valid_buildings.geometry, valid_buildings['min_height']) 
                               if pd.notna(min_h)]
            if min_height_shapes:
                min_heights_raster = features.rasterize(
                    min_height_shapes,
                    out_shape=(grid_size[1], grid_size[0]),
                    transform=transform,
                    fill=0,
                    dtype=np.float64
                )

    building_height_grid = from_rasterio_layout(height_raster)
    building_id_grid     = from_rasterio_layout(id_raster)
    min_heights          = from_rasterio_layout(min_heights_raster)

    flat_bmh = building_min_height_grid.reshape(-1)
    flat_height = building_height_grid.reshape(-1)
    flat_minh = min_heights.reshape(-1)
    for idx in range(flat_bmh.size):
        h = flat_height[idx]
        if h > 0:
            flat_bmh[idx] = [[flat_minh[idx], h]]
        else:
            flat_bmh[idx] = []

    return building_height_grid, building_min_height_grid, building_id_grid, filtered_gdf


def _rect(rot=0.0, lon0=139.70, lat0=35.68, w=0.004, h=0.003):
    t = np.deg2rad(rot)
    r = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    pts = np.array([[0, 0], [w, 0], [w, h], [0, h]]) @ r.T
    return [(lon0 + a, lat0 + b) for a, b in pts]


def _gdf(rect, n=200, seed=0, drop=()):
    rng = np.random.default_rng(seed)
    xs = [p[0] for p in rect]
    ys = [p[1] for p in rect]
    x = rng.uniform(min(xs), max(xs), n)
    y = rng.uniform(min(ys), max(ys), n)
    d = rng.uniform(0.00003, 0.0003, n)
    h = rng.uniform(3, 60, n)
    h[::11] = 0.0
    h[::13] = np.nan
    geoms = [box(a, b, a + e, b + e) for a, b, e in zip(x, y, d)]
    geoms[5] = Polygon([(x[5], y[5]), (x[5] + 1e-4, y[5] + 1e-4), (x[5] + 1e-4, y[5]), (x[5], y[5] + 1e-4)])
    g = gpd.GeoDataFrame({"height": h, "min_height": rng.uniform(0, 3, n), "id": np.arange(n) + 1,
                          "is_inner": rng.random(n) < 0.05}, geometry=geoms, crs="EPSG:4326")
    g.loc[g.index[::17], "min_height"] = np.nan
    return g.drop(columns=list(drop))


def _args(rect, gdf, complement_height):
    geom = compute_grid_geometry(rect, 5.0)
    return (gdf, geom["grid_size"], geom["adj_mesh"], geom["origin"], geom["u_vec"], geom["v_vec"],
            rect, complement_height)


def _same(new, old):
    np.testing.assert_array_equal(new[0], old[0])
    np.testing.assert_array_equal(new[2], old[2])
    assert repr(new[1].tolist()) == repr(old[1].tolist())
    pd.testing.assert_frame_equal(new[3], old[3])


@pytest.mark.parametrize("rot", [0.0, 20.0])
@pytest.mark.parametrize("complement_height", [None, 12.0])
@pytest.mark.parametrize("drop", [(), ("min_height", "is_inner", "id")])
def test_matches_legacy(rot, complement_height, drop):
    rect = _rect(rot)
    gdf = _gdf(rect, seed=int(rot), drop=drop)
    _same(bmod._process_with_rasterio(*_args(rect, gdf, complement_height)),
          _legacy_process_with_rasterio(*_args(rect, gdf, complement_height)))


def test_each_valid_regular_building_is_mapped_once(monkeypatch):
    rect = _rect()
    gdf = _gdf(rect, seed=3)
    calls = {"n": 0}

    def counting_mapping(geom):
        calls["n"] += 1
        return mapping(geom)

    monkeypatch.setattr(bmod, "mapping", counting_mapping)
    bmod._process_with_rasterio(*_args(rect, gdf, None))
    regular = gdf[~gdf["is_inner"].astype(bool)]
    n_valid_regular = int(regular.geometry.is_valid.sum())
    n_valid_inner = int(gdf[gdf["is_inner"].astype(bool)].geometry.is_valid.sum())
    assert calls["n"] == n_valid_regular + n_valid_inner


def test_empty_input():
    rect = _rect()
    gdf = _gdf(rect).iloc[:0]
    _same(bmod._process_with_rasterio(*_args(rect, gdf, None)),
          _legacy_process_with_rasterio(*_args(rect, gdf, None)))
