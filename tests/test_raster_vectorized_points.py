"""Differential tests for vectorized point/box construction (ADR 0008).

The _legacy_* functions are the verbatim pre-optimization implementations
(docstrings stripped) of create_vegetation_height_grid_from_gdf_polygon,
create_dem_grid_from_gdf_polygon, grid_to_geodataframe and
grid_to_point_geodataframe. Outputs must be identical.
"""
import warnings  # noqa: F401  (used by the legacy bodies)

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import shapely
from pyproj import CRS
from shapely.geometry import Point, Polygon, box

from voxcity.geoprocessor.raster import canopy, export
from voxcity.geoprocessor.raster.canopy import (
    _ensure_active_geometry,
    _logger,
    _validate_meshsize,
    create_dem_grid_from_gdf_polygon,
    create_vegetation_height_grid_from_gdf_polygon,
)
from voxcity.geoprocessor.raster.core import compute_cell_center_coords, normalize_gdf_crs
from voxcity.geoprocessor.raster.export import grid_to_geodataframe, grid_to_point_geodataframe
from voxcity.geoprocessor.utils import setup_transformer


def _legacy_veg(veg_gdf, mesh_size, polygon):
    _validate_meshsize(mesh_size)
    veg_gdf = normalize_gdf_crs(_ensure_active_geometry(veg_gdf))

    if 'height' not in veg_gdf.columns:
        raise ValueError("Vegetation GeoDataFrame must have a 'height' column.")

    if isinstance(polygon, Polygon):
        rectangle_vertices = list(polygon.exterior.coords[:-1])
    elif isinstance(polygon, list):
        rectangle_vertices = polygon
    else:
        raise ValueError("polygon must be a list of (lon, lat) or a shapely Polygon.")

    cc = compute_cell_center_coords(rectangle_vertices, mesh_size)
    if cc is None:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    nx, ny = cc["grid_size"]
    dx, dy = cc["adj_mesh"]
    if nx <= 1 and ny <= 1 and dx < mesh_size and dy < mesh_size:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    center_lons = cc["lons"].ravel()
    center_lats = cc["lats"].ravel()

    grid_points = gpd.GeoDataFrame(
        geometry=[Point(lon, lat) for lon, lat in zip(center_lons, center_lats)],
        crs="EPSG:4326"
    )

    joined = gpd.sjoin(
        grid_points,
        veg_gdf[['height', 'geometry']],
        how='left',
        predicate='intersects'
    )

    joined_agg = (
        joined.groupby(joined.index).agg({'height': 'max'})
    )

    veg_grid = np.zeros(nx * ny, dtype=float)
    for i, row_data in joined_agg.iterrows():
        if not np.isnan(row_data['height']):
            veg_grid[i] = row_data['height']

    veg_grid = veg_grid.reshape(nx, ny)
    return veg_grid


def _legacy_dem(terrain_gdf, mesh_size, polygon):
    _validate_meshsize(mesh_size)
    terrain_gdf = normalize_gdf_crs(_ensure_active_geometry(terrain_gdf))

    if isinstance(polygon, Polygon):
        rectangle_vertices = list(polygon.exterior.coords[:-1])
    elif isinstance(polygon, list):
        rectangle_vertices = polygon
    else:
        raise ValueError("`polygon` must be a list of (lon, lat) or a shapely Polygon.")

    cc = compute_cell_center_coords(rectangle_vertices, mesh_size)
    if cc is None:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    nx, ny = cc["grid_size"]
    dx, dy = cc["adj_mesh"]
    if nx <= 1 and ny <= 1 and dx < mesh_size and dy < mesh_size:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    center_lons = cc["lons"].ravel()
    center_lats = cc["lats"].ravel()

    grid_points = gpd.GeoDataFrame(
        geometry=[Point(lon, lat) for lon, lat in zip(center_lons, center_lats)],
        crs="EPSG:4326"
    )

    if 'elevation' not in terrain_gdf.columns:
        raise ValueError("terrain_gdf must have an 'elevation' column.")

    try:
        clon = float(np.mean(center_lons))
        clat = float(np.mean(center_lats))
        zone = int((clon + 180.0) // 6) + 1
        epsg_proj = 32600 + zone if clat >= 0 else 32700 + zone
        terrain_proj = terrain_gdf.to_crs(epsg=epsg_proj)
        grid_points_proj = grid_points.to_crs(epsg=epsg_proj)

        grid_points_elev = gpd.sjoin_nearest(
            grid_points_proj,
            terrain_proj[['elevation', 'geometry']],
            how="left",
            distance_col="dist_to_terrain"
        )
        grid_points_elev.index = grid_points.index
    except Exception:  # pyproj CRS transform can fail for edge-case zones; fall back to unprojected join
        _logger.debug("Projected sjoin_nearest failed; retrying in original CRS", exc_info=True)
        grid_points_elev = gpd.sjoin_nearest(
            grid_points,
            terrain_gdf[['elevation', 'geometry']],
            how="left",
            distance_col="dist_to_terrain"
        )

    dem_grid = np.full(nx * ny, np.nan, dtype=float)
    for i, elevation_val in zip(grid_points_elev.index, grid_points_elev['elevation']):
        dem_grid[i] = elevation_val

    dem_grid = dem_grid.reshape(nx, ny)
    return dem_grid


def _legacy_g2g(grid_ori, rectangle_vertices, meshsize):
    # Grids arrive in uv_m (SOUTH_UP) after Phase 3: row 0 is the southern edge.
    grid = grid_ori.copy()

    min_lon = min(v[0] for v in rectangle_vertices)
    max_lon = max(v[0] for v in rectangle_vertices)
    min_lat = min(v[1] for v in rectangle_vertices)
    max_lat = max(v[1] for v in rectangle_vertices)

    rows, cols = grid.shape

    transformer_to_mercator = setup_transformer("EPSG:4326", "EPSG:3857")
    transformer_to_wgs84 = setup_transformer("EPSG:3857", "EPSG:4326")

    min_x, min_y = transformer_to_mercator.transform(min_lon, min_lat)
    max_x, max_y = transformer_to_mercator.transform(max_lon, max_lat)

    cell_size_x = (max_x - min_x) / cols
    cell_size_y = (max_y - min_y) / rows

    # Vectorized: compute all cell edges at once
    j_idx = np.arange(cols)
    i_idx = np.arange(rows)
    cell_min_xs = min_x + j_idx * cell_size_x
    cell_max_xs = min_x + (j_idx + 1) * cell_size_x
    cell_min_ys = min_y + i_idx * cell_size_y
    cell_max_ys = min_y + (i_idx + 1) * cell_size_y

    # Meshgrid for all cells (row-major: i varies slowest)
    jj, ii = np.meshgrid(j_idx, i_idx)
    min_xs_flat = cell_min_xs[jj.ravel()]
    max_xs_flat = cell_max_xs[jj.ravel()]
    min_ys_flat = cell_min_ys[ii.ravel()]
    max_ys_flat = cell_max_ys[ii.ravel()]

    # Batch transform all corners to WGS84
    min_lons, min_lats = transformer_to_wgs84.transform(min_xs_flat, min_ys_flat)
    max_lons, max_lats = transformer_to_wgs84.transform(max_xs_flat, max_ys_flat)

    polygons = [box(lo1, la1, lo2, la2) for lo1, la1, lo2, la2 in zip(min_lons, min_lats, max_lons, max_lats)]
    values = grid.ravel().tolist()

    gdf = gpd.GeoDataFrame({'geometry': polygons, 'value': values}, crs=CRS.from_epsg(4326))
    return gdf


def _legacy_g2p(grid_ori, rectangle_vertices, meshsize):

    # Grids arrive in uv_m (SOUTH_UP) after Phase 3: row 0 is the southern edge.
    grid = grid_ori.copy()

    min_lon = min(v[0] for v in rectangle_vertices)
    max_lon = max(v[0] for v in rectangle_vertices)
    min_lat = min(v[1] for v in rectangle_vertices)
    max_lat = max(v[1] for v in rectangle_vertices)

    rows, cols = grid.shape

    transformer_to_mercator = setup_transformer("EPSG:4326", "EPSG:3857")
    transformer_to_wgs84 = setup_transformer("EPSG:3857", "EPSG:4326")

    min_x, min_y = transformer_to_mercator.transform(min_lon, min_lat)
    max_x, max_y = transformer_to_mercator.transform(max_lon, max_lat)

    cell_size_x = (max_x - min_x) / cols
    cell_size_y = (max_y - min_y) / rows

    # Vectorized: compute all cell centers at once
    j_idx = np.arange(cols)
    i_idx = np.arange(rows)
    center_xs = min_x + (j_idx + 0.5) * cell_size_x
    center_ys = min_y + (i_idx + 0.5) * cell_size_y

    jj, ii = np.meshgrid(j_idx, i_idx)
    cx_flat = center_xs[jj.ravel()]
    cy_flat = center_ys[ii.ravel()]

    # Batch transform to WGS84
    lons, lats = transformer_to_wgs84.transform(cx_flat, cy_flat)

    points = [Point(lo, la) for lo, la in zip(lons, lats)]
    values = grid.ravel().tolist()

    gdf = gpd.GeoDataFrame({'geometry': points, 'value': values}, crs=CRS.from_epsg(4326))
    return gdf


def _rect(rot_deg=0.0, lon0=139.70, lat0=35.68, w=0.004, h=0.003):
    t = np.deg2rad(rot_deg)
    r = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    pts = np.array([[0, 0], [w, 0], [w, h], [0, h]]) @ r.T
    return [(lon0 + a, lat0 + b) for a, b in pts]


def _veg_gdf(rect, n=120, seed=0, with_nan=True):
    rng = np.random.default_rng(seed)
    xs = [p[0] for p in rect]
    ys = [p[1] for p in rect]
    x = rng.uniform(min(xs), max(xs), n)
    y = rng.uniform(min(ys), max(ys), n)
    d = rng.uniform(0.00005, 0.0004, n)
    h = rng.uniform(1, 30, n)
    if with_nan:
        h[::9] = np.nan
    return gpd.GeoDataFrame({"height": h},
                            geometry=[box(a, b, a + e, b + e) for a, b, e in zip(x, y, d)],
                            crs="EPSG:4326")


@pytest.mark.parametrize("rot", [0.0, 25.0])
@pytest.mark.parametrize("seed", [0, 1])
def test_veg_grid_matches_legacy(rot, seed):
    rect = _rect(rot)
    gdf = _veg_gdf(rect, seed=seed)
    new = create_vegetation_height_grid_from_gdf_polygon(gdf, 5.0, rect)
    old = _legacy_veg(gdf, 5.0, rect)
    np.testing.assert_array_equal(new, old)
    assert (new > 0).any()


def test_veg_grid_integer_heights_and_polygon_input():
    rect = _rect(10.0)
    gdf = _veg_gdf(rect, seed=4, with_nan=False)
    gdf["height"] = np.round(gdf["height"]).astype(int)
    poly = Polygon(rect + [rect[0]])
    np.testing.assert_array_equal(
        create_vegetation_height_grid_from_gdf_polygon(gdf, 5.0, poly), _legacy_veg(gdf, 5.0, poly))


def _terrain(rect, seed=0, duplicate_points=False):
    rng = np.random.default_rng(seed)
    xs = [p[0] for p in rect]
    ys = [p[1] for p in rect]
    gx, gy = np.meshgrid(np.linspace(min(xs), max(xs), 9), np.linspace(min(ys), max(ys), 7))
    pts = [Point(a, b) for a, b in zip(gx.ravel(), gy.ravel())]
    elev = list(rng.uniform(0, 50, len(pts)))
    if duplicate_points:
        # identical locations -> equidistant matches -> several rows per cell
        pts += pts[:20]
        elev += list(rng.uniform(100, 200, 20))
    return gpd.GeoDataFrame({"elevation": elev}, geometry=pts, crs="EPSG:4326")


@pytest.mark.parametrize("rot", [0.0, 30.0])
@pytest.mark.parametrize("dups", [False, True])
def test_dem_grid_matches_legacy(rot, dups):
    rect = _rect(rot)
    terr = _terrain(rect, seed=2, duplicate_points=dups)
    new = create_dem_grid_from_gdf_polygon(terr, 5.0, rect)
    old = _legacy_dem(terr, 5.0, rect)
    np.testing.assert_array_equal(new, old)
    assert np.isfinite(new).all()


@pytest.mark.parametrize("shape", [(40, 55), (1, 3), (7, 1)])
def test_grid_to_geodataframe_matches_legacy(shape):
    rect = _rect(0.0)
    grid = np.random.default_rng(5).uniform(0, 1, shape)
    for new_fn, old_fn in ((grid_to_geodataframe, _legacy_g2g),
                           (grid_to_point_geodataframe, _legacy_g2p)):
        new = new_fn(grid, rect, 5.0)
        old = old_fn(grid, rect, 5.0)
        assert new.crs == old.crs
        assert list(new.columns) == list(old.columns)
        assert new["value"].tolist() == old["value"].tolist()
        assert list(new.geometry.geom_type) == list(old.geometry.geom_type)
        np.testing.assert_array_equal(shapely.get_coordinates(new.geometry.values),
                                      shapely.get_coordinates(old.geometry.values))


def test_boxes_helper_matches_shapely_box():
    rng = np.random.default_rng(1)
    a = rng.uniform(0, 1, (50, 4))
    minx, maxx = np.minimum(a[:, 0], a[:, 1]), np.maximum(a[:, 0], a[:, 1])
    miny, maxy = np.minimum(a[:, 2], a[:, 3]), np.maximum(a[:, 2], a[:, 3])
    got = export._boxes(minx, miny, maxx, maxy)
    ref = [box(*t) for t in zip(minx, miny, maxx, maxy)]
    for g, r in zip(got, ref):
        assert list(g.exterior.coords) == list(r.exterior.coords)


def test_cell_center_points_matches_point_list():
    lons = np.array([139.7, 139.71, 0.0])
    lats = np.array([35.6, 35.61, -1.5])
    got = canopy._cell_center_points(lons, lats)
    assert [(p.x, p.y) for p in got] == [(p.x, p.y) for p in (Point(a, b) for a, b in zip(lons, lats))]
