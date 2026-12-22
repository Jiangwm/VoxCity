"""V117 (ADR 0117): GeoDataFrame basemap visualizers require geometry."""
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


def _polygon_gdf(*, crs="EPSG:4326"):
    return gpd.GeoDataFrame(
        {"value": [10.0], "geometry": [POLY]},
        geometry="geometry",
        crs=crs,
    )


def _point_gdf(*, crs="EPSG:4326"):
    return gpd.GeoDataFrame(
        {"value": [10.0], "geometry": [POINT]},
        geometry="geometry",
        crs=crs,
    )


def test_numerical_gdf_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"value": [10.0]})
    with pytest.raises(ValueError, match="geometry"):
        visualize_numerical_gdf_on_basemap(gdf)


def test_numerical_gdf_none_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        visualize_numerical_gdf_on_basemap(None)


def test_point_gdf_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"value": [10.0]})
    with pytest.raises(ValueError, match="geometry"):
        visualize_point_gdf_on_basemap(gdf)


def test_point_gdf_none_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        visualize_point_gdf_on_basemap(None)


@patch("matplotlib.pyplot.show")
@patch("contextily.add_basemap")
def test_inactive_polygon_geometry_still_visualizes(mock_basemap, mock_show):
    gdf = gpd.GeoDataFrame({"value": [10.0], "geometry": [POLY]})
    visualize_numerical_gdf_on_basemap(gdf, input_crs="EPSG:4326")
    mock_show.assert_called_once()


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
