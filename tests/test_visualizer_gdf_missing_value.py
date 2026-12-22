"""V125 (ADR 0125): GeoDataFrame basemap visualizers require a value column."""
from unittest.mock import patch

import geopandas as gpd
import pytest
from shapely.geometry import Point, Polygon

from voxcity.visualizer.grids import (
    visualize_numerical_gdf_on_basemap,
    visualize_point_gdf_on_basemap,
)


POLY = Polygon([(139.7, 35.6), (139.705, 35.6), (139.705, 35.605), (139.7, 35.605)])
POINT = Point(139.70, 35.60)


def _polygon_gdf():
    return gpd.GeoDataFrame(
        {"value": [10.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def _point_gdf():
    return gpd.GeoDataFrame(
        {"value": [10.0], "geometry": [POINT]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def test_numerical_gdf_missing_value_raises_value_error():
    gdf = gpd.GeoDataFrame({"geometry": [POLY]}, geometry="geometry", crs="EPSG:4326")
    with pytest.raises(ValueError, match="value"):
        visualize_numerical_gdf_on_basemap(gdf)


def test_point_gdf_missing_value_raises_value_error():
    gdf = gpd.GeoDataFrame({"geometry": [POINT]}, geometry="geometry", crs="EPSG:4326")
    with pytest.raises(ValueError, match="value"):
        visualize_point_gdf_on_basemap(gdf)


def test_empty_numerical_gdf_without_value_raises_value_error():
    gdf = gpd.GeoDataFrame({"geometry": []}, geometry="geometry", crs="EPSG:4326")
    with pytest.raises(ValueError, match="value"):
        visualize_numerical_gdf_on_basemap(gdf)


def test_custom_value_name_missing_raises_value_error():
    with pytest.raises(ValueError, match="height"):
        visualize_numerical_gdf_on_basemap(_polygon_gdf(), value_name="height")


@patch("matplotlib.pyplot.show")
@patch("contextily.add_basemap")
def test_polygon_gdf_still_visualizes(mock_basemap, mock_show):
    visualize_numerical_gdf_on_basemap(_polygon_gdf())
    mock_show.assert_called_once()


@patch("matplotlib.pyplot.show")
@patch("contextily.add_basemap")
def test_point_gdf_still_visualizes(mock_basemap, mock_show):
    visualize_point_gdf_on_basemap(_point_gdf())
    mock_show.assert_called_once()


@patch("matplotlib.pyplot.show")
@patch("contextily.add_basemap")
def test_empty_value_gdf_still_visualizes(mock_basemap, mock_show):
    gdf = gpd.GeoDataFrame(
        {"value": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:4326",
    )
    visualize_numerical_gdf_on_basemap(gdf)
    mock_show.assert_called_once()
