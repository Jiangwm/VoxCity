"""V118 (ADR 0118): building GeoJSON conversion requires geometry."""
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


def _building_gdf():
    return gpd.GeoDataFrame(
        {"id": [1], "height": [12.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def test_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [12.0]})
    with pytest.raises(ValueError, match="geometry"):
        filter_and_convert_gdf_to_geojson(gdf, RECT)


def test_none_table_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        filter_and_convert_gdf_to_geojson(None, RECT)


def test_empty_table_without_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [], "height": []})
    with pytest.raises(ValueError, match="geometry"):
        filter_and_convert_gdf_to_geojson(gdf, RECT)


def test_inactive_geometry_with_crs_still_converts():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "height": [12.0], "geometry": [POLY]},
        crs="EPSG:4326",
    )
    features = filter_and_convert_gdf_to_geojson(gdf, RECT)
    assert len(features) == 1
    assert features[0]["properties"]["height"] == 12.0


def test_geometry_table_still_converts():
    features = filter_and_convert_gdf_to_geojson(_building_gdf(), RECT)
    assert len(features) == 1
    assert features[0]["geometry"]["type"] == "Polygon"


def test_empty_geometry_table_still_returns_no_features():
    gdf = gpd.GeoDataFrame(
        {"id": [], "height": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:4326",
    )
    assert filter_and_convert_gdf_to_geojson(gdf, RECT) == []
