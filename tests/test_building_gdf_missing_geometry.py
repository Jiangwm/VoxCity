"""V105 (ADR 0105): building GDF rasterization requires a geometry column."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.raster.buildings import (
    create_building_height_grid_from_gdf_polygon,
)


RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]
POLY = box(139.7710, 35.6470, 139.7730, 35.6490)


def test_missing_geometry_column_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [10.0]})
    with pytest.raises(ValueError, match="geometry"):
        create_building_height_grid_from_gdf_polygon(
            gdf, 50.0, RECT, quiet=True)


def test_none_table_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        create_building_height_grid_from_gdf_polygon(
            None, 50.0, RECT, quiet=True)


def test_complement_table_without_geometry_raises_value_error():
    base = gpd.GeoDataFrame(
        {"id": [1], "height": [0.0], "geometry": [POLY]},
        crs="EPSG:4326")
    complement = gpd.GeoDataFrame({"id": [1], "height": [12.0]})
    with pytest.raises(ValueError, match="geometry"):
        create_building_height_grid_from_gdf_polygon(
            base, 50.0, RECT, gdf_comp=complement, quiet=True)


def test_geometry_column_still_rasterizes():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "height": [10.0], "geometry": [POLY]},
        crs="EPSG:4326")
    height, _, _, filtered = create_building_height_grid_from_gdf_polygon(
        gdf, 50.0, RECT, quiet=True)
    assert height.shape == (9, 9)
    assert float(np.max(height)) == 10.0
    assert len(filtered) == 1


def test_empty_table_with_geometry_still_returns_zeros():
    empty = gpd.GeoDataFrame(
        columns=["id", "height", "geometry"], geometry="geometry", crs="EPSG:4326")
    height, _, _, filtered = create_building_height_grid_from_gdf_polygon(
        empty, 50.0, RECT, quiet=True)
    assert height.shape == (9, 9)
    assert float(np.max(height)) == 0.0
    assert len(filtered) == 0
