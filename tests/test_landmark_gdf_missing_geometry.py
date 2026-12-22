"""V110 (ADR 0110): landmark lookup requires a geometry column."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.selection import (
    find_building_containing_point,
    get_buildings_in_drawn_polygon,
)


POLY = box(139.7710, 35.6470, 139.7730, 35.6490)
POINT = (139.7720, 35.6480)
DRAWN = [{
    "vertices": [
        (139.7705, 35.6465), (139.7730, 35.6465),
        (139.7730, 35.6490), (139.7705, 35.6490),
    ]
}]


def test_point_lookup_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [42], "height": [15.0]})
    with pytest.raises(ValueError, match="geometry"):
        find_building_containing_point(gdf, POINT)


def test_drawn_lookup_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [42], "height": [15.0]})
    with pytest.raises(ValueError, match="geometry"):
        get_buildings_in_drawn_polygon(gdf, DRAWN, operation="intersect")


def test_point_lookup_none_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        find_building_containing_point(None, POINT)


def test_inactive_geometry_still_selects_building():
    gdf = gpd.GeoDataFrame({"id": [42], "geometry": [POLY]})
    assert find_building_containing_point(gdf, POINT) == [42]
    assert get_buildings_in_drawn_polygon(gdf, DRAWN, operation="intersect") == [42]


def test_geometry_table_still_selects_building():
    gdf = gpd.GeoDataFrame(
        {"id": [42], "geometry": [POLY]}, geometry="geometry", crs="EPSG:4326")
    assert find_building_containing_point(gdf, POINT) == [42]
    assert get_buildings_in_drawn_polygon(gdf, DRAWN, operation="within") == [42]


def test_empty_geometry_table_still_returns_no_buildings():
    empty = gpd.GeoDataFrame(
        {"id": [], "geometry": []}, geometry="geometry", crs="EPSG:4326")
    assert find_building_containing_point(empty, POINT) == []
    assert get_buildings_in_drawn_polygon(empty, DRAWN, operation="intersect") == []
