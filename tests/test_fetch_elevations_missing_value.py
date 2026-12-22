"""V124 (ADR 0124): elevation join requires the DEM elevation column."""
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


def test_missing_value_raises_value_error():
    dem = gpd.GeoDataFrame(
        {"geometry": [box(0, 0, 100, 100)]},
        geometry="geometry",
        crs="EPSG:3857",
    )
    with pytest.raises(ValueError, match="value"):
        fetch_elevations_for_points(_points(), dem)


def test_empty_dem_without_value_raises_value_error():
    dem = gpd.GeoDataFrame(
        {"geometry": []},
        geometry="geometry",
        crs="EPSG:3857",
    )
    with pytest.raises(ValueError, match="value"):
        fetch_elevations_for_points(_points(), dem)


def test_custom_elevation_col_missing_raises_value_error():
    with pytest.raises(ValueError, match="elevation"):
        fetch_elevations_for_points(_points(), _dem(), elevation_col="elevation")


def test_value_table_still_joins():
    joined = fetch_elevations_for_points(_points(), _dem())
    assert list(joined["elevation"]) == [100.0]


def test_empty_value_dem_still_returns_missing_elevation():
    dem = gpd.GeoDataFrame(
        {"value": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:3857",
    )
    joined = fetch_elevations_for_points(_points(), dem)
    assert len(joined) == 1
    assert joined["elevation"].isna().all()
