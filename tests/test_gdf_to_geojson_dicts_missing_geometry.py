"""V127 (ADR 0127): generic GeoJSON conversion requires a geometry column."""
import geopandas as gpd
import pytest
from shapely.geometry import Polygon

from voxcity.geoprocessor.conversion import gdf_to_geojson_dicts


POLY = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])


def test_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [10.0]})
    with pytest.raises(ValueError, match="geometry"):
        gdf_to_geojson_dicts(gdf)


def test_empty_table_without_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": []})
    with pytest.raises(ValueError, match="geometry"):
        gdf_to_geojson_dicts(gdf)


def test_none_table_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        gdf_to_geojson_dicts(None)


def test_inactive_geometry_still_converts():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "height": [10.0], "geometry": [POLY]},
        crs="EPSG:4326",
    )
    features = gdf_to_geojson_dicts(gdf)
    assert len(features) == 1
    assert features[0]["geometry"]["type"] == "Polygon"


def test_geometry_table_still_converts():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "height": [10.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )
    features = gdf_to_geojson_dicts(gdf)
    assert len(features) == 1
    assert features[0]["properties"]["height"] == 10.0
    assert features[0]["geometry"]["type"] == "Polygon"


def test_empty_geometry_table_still_converts():
    gdf = gpd.GeoDataFrame(
        {"id": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:4326",
    )
    assert gdf_to_geojson_dicts(gdf) == []
