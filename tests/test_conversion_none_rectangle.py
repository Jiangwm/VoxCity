"""V139 (ADR 0139): building GeoJSON conversion requires rectangle vertices."""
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


def test_none_rectangle_raises_value_error():
    with pytest.raises(ValueError, match="Rectangle vertices"):
        filter_and_convert_gdf_to_geojson(_building_gdf(), None)


def test_empty_rectangle_raises_value_error():
    with pytest.raises(ValueError, match="Rectangle vertices"):
        filter_and_convert_gdf_to_geojson(_building_gdf(), [])


def test_none_vertex_raises_value_error():
    with pytest.raises(ValueError, match="coordinate pair"):
        filter_and_convert_gdf_to_geojson(
            _building_gdf(), [None, RECT[1], RECT[2], RECT[3]]
        )


def test_incomplete_vertex_raises_value_error():
    with pytest.raises(ValueError, match="coordinate pair"):
        filter_and_convert_gdf_to_geojson(
            _building_gdf(), [(139.770,), RECT[1], RECT[2], RECT[3]]
        )


def test_missing_height_still_raises_before_rectangle_check():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )
    with pytest.raises(ValueError, match="height"):
        filter_and_convert_gdf_to_geojson(gdf, None)


def test_valid_rectangle_still_converts():
    features = filter_and_convert_gdf_to_geojson(_building_gdf(), RECT)
    assert len(features) == 1
    assert features[0]["properties"]["height"] == 12.0


def test_empty_height_table_still_returns_no_features():
    gdf = gpd.GeoDataFrame(
        {"id": [], "height": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:4326",
    )
    assert filter_and_convert_gdf_to_geojson(gdf, RECT) == []
