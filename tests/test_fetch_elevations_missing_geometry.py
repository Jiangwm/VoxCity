"""V122 (ADR 0122): elevation join requires geometry on points and DEM."""
import geopandas as gpd
import pytest
from shapely.geometry import Point, box

from voxcity.geoprocessor.network import fetch_elevations_for_points


def _points():
    return gpd.GeoDataFrame(
        {"id": [1], "geometry": [Point(50, 50)]},
        geometry="geometry",
        crs="EPSG:3857",
    )


def _dem():
    return gpd.GeoDataFrame(
        {"value": [100.0], "geometry": [box(0, 0, 100, 100)]},
        geometry="geometry",
        crs="EPSG:3857",
    )


def test_points_without_geometry_raise_value_error():
    points = gpd.GeoDataFrame({"id": [1]})
    with pytest.raises(ValueError, match="geometry"):
        fetch_elevations_for_points(points, _dem())


def test_dem_without_geometry_raises_value_error():
    dem = gpd.GeoDataFrame({"value": [100.0]})
    with pytest.raises(ValueError, match="geometry"):
        fetch_elevations_for_points(_points(), dem)


def test_none_points_raise_value_error():
    with pytest.raises(ValueError, match="geometry"):
        fetch_elevations_for_points(None, _dem())


def test_none_dem_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        fetch_elevations_for_points(_points(), None)


def test_inactive_geometry_still_joins():
    points = gpd.GeoDataFrame(
        {"id": [1], "geometry": [Point(50, 50)]},
        crs="EPSG:3857",
    )
    dem = gpd.GeoDataFrame(
        {"value": [100.0], "geometry": [box(0, 0, 100, 100)]},
        crs="EPSG:3857",
    )
    joined = fetch_elevations_for_points(points, dem)
    assert list(joined["elevation"]) == [100.0]


def test_geometry_tables_still_join():
    joined = fetch_elevations_for_points(_points(), _dem())
    assert list(joined["elevation"]) == [100.0]


def test_empty_point_table_still_returns_no_rows():
    points = gpd.GeoDataFrame(
        {"id": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:3857",
    )
    joined = fetch_elevations_for_points(points, _dem())
    assert len(joined) == 0
