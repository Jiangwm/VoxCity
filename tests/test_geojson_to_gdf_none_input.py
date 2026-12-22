"""V130 (ADR 0130): GeoJSON-to-table conversion requires a feature list."""
import geopandas as gpd
import pytest

from voxcity.geoprocessor.conversion import geojson_to_gdf


FEATURE = {
    "type": "Feature",
    "properties": {"id": 1, "height": 10.0},
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
    },
}


def test_none_input_raises_value_error():
    with pytest.raises(ValueError, match="GeoJSON"):
        geojson_to_gdf(None)


def test_none_feature_raises_value_error():
    with pytest.raises(ValueError, match="feature"):
        geojson_to_gdf([None])


def test_valid_feature_still_converts():
    gdf = geojson_to_gdf([FEATURE])
    assert isinstance(gdf, gpd.GeoDataFrame)
    assert len(gdf) == 1
    assert gdf.iloc[0]["height"] == 10.0
    assert gdf.geometry.iloc[0].geom_type == "Polygon"


def test_empty_list_still_converts():
    gdf = geojson_to_gdf([])
    assert isinstance(gdf, gpd.GeoDataFrame)
    assert len(gdf) == 0
    assert gdf.crs.to_epsg() == 4326


def test_missing_geometry_still_converts():
    gdf = geojson_to_gdf([{"type": "Feature", "properties": {"height": 10.0}}])
    assert len(gdf) == 1
    assert gdf.iloc[0].geometry is None
