"""V121 (ADR 0121): building GeoJSON conversion requires a height column."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.conversion import filter_and_convert_gdf_to_geojson


POLY = box(139.7710, 35.6470, 139.7730, 35.6490)
RECT = [
    (139.770, 35.646),
    (139.770, 35.650),
    (139.775, 35.650),
    (139.775, 35.646),
]


def test_missing_height_raises_value_error():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )
    with pytest.raises(ValueError, match="height"):
        filter_and_convert_gdf_to_geojson(gdf, RECT)


def test_empty_table_without_height_raises_value_error():
    gdf = gpd.GeoDataFrame(
        {"id": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:4326",
    )
    with pytest.raises(ValueError, match="height"):
        filter_and_convert_gdf_to_geojson(gdf, RECT)


def test_height_table_still_converts():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "height": [12.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )
    features = filter_and_convert_gdf_to_geojson(gdf, RECT)
    assert len(features) == 1
    assert features[0]["properties"]["height"] == 12.0


def test_empty_height_table_still_returns_no_features():
    gdf = gpd.GeoDataFrame(
        {"id": [], "height": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:4326",
    )
    assert filter_and_convert_gdf_to_geojson(gdf, RECT) == []
