"""V120 (ADR 0120): landmark lookup uses row positions when id is missing."""
import numpy as np
import geopandas as gpd
from shapely.geometry import box

from voxcity.geoprocessor.raster.buildings import (
    create_building_height_grid_from_gdf_polygon,
)
from voxcity.geoprocessor.selection import (
    find_building_containing_point,
    get_buildings_in_drawn_polygon,
)


RECT = [
    (139.770, 35.646),
    (139.770, 35.650),
    (139.775, 35.650),
    (139.775, 35.646),
]
POLY_A = box(139.7710, 35.6470, 139.7730, 35.6490)
POLY_B = box(139.7732, 35.6470, 139.7745, 35.6485)
POINT_A = (139.7720, 35.6480)
POINT_B = (139.7738, 35.6477)
DRAWN = [{"vertices": RECT}]


def _table_without_id():
    return gpd.GeoDataFrame(
        {"height": [12.0, 8.0], "geometry": [POLY_A, POLY_B]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def test_point_lookup_without_id_returns_row_positions():
    gdf = _table_without_id()
    assert find_building_containing_point(gdf, POINT_A) == [0]
    assert find_building_containing_point(gdf, POINT_B) == [1]


def test_drawn_lookup_without_id_returns_row_positions():
    gdf = _table_without_id()
    assert sorted(get_buildings_in_drawn_polygon(gdf, DRAWN, operation="intersect")) == [0, 1]


def test_lookup_ids_match_rasterized_building_id_grid():
    gdf = _table_without_id()
    height_grid, _, id_grid, filtered = create_building_height_grid_from_gdf_polygon(
        gdf, 10, RECT
    )
    assert list(filtered["id"]) == [0, 1]
    assert set(np.unique(id_grid[height_grid > 0]).astype(int)) == {0, 1}
    assert find_building_containing_point(gdf, POINT_A) == [0]
    assert find_building_containing_point(gdf, POINT_B) == [1]


def test_existing_id_column_is_unchanged():
    gdf = gpd.GeoDataFrame(
        {"id": [42, 7], "height": [12.0, 8.0], "geometry": [POLY_A, POLY_B]},
        geometry="geometry",
        crs="EPSG:4326",
    )
    assert find_building_containing_point(gdf, POINT_A) == [42]
    assert find_building_containing_point(gdf, POINT_B) == [7]
