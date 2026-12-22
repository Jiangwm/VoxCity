"""V104 (ADR 0104): land-cover GDF rasterization requires a class column."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.raster.landcover import create_land_cover_grid_from_gdf_polygon


RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]
POLY = box(139.7710, 35.6470, 139.7730, 35.6490)


def test_missing_class_column_raises_value_error():
    gdf = gpd.GeoDataFrame({"geometry": [POLY]}, crs="EPSG:4326")
    with pytest.raises(ValueError, match="class"):
        create_land_cover_grid_from_gdf_polygon(
            gdf, 50.0, "OpenStreetMap", RECT, detect_ocean=False, land_polygon=None)


def test_empty_table_without_class_raises_value_error():
    with pytest.raises(ValueError, match="class"):
        create_land_cover_grid_from_gdf_polygon(
            gpd.GeoDataFrame(), 50.0, "OpenStreetMap", RECT,
            detect_ocean=False, land_polygon=None)


def test_none_table_raises_value_error():
    with pytest.raises(ValueError, match="class"):
        create_land_cover_grid_from_gdf_polygon(
            None, 50.0, "OpenStreetMap", RECT,
            detect_ocean=False, land_polygon=None)


def test_class_column_still_rasterizes():
    gdf = gpd.GeoDataFrame({"class": ["Tree"], "geometry": [POLY]}, crs="EPSG:4326")
    grid = create_land_cover_grid_from_gdf_polygon(
        gdf, 50.0, "OpenStreetMap", RECT, detect_ocean=False, land_polygon=None)
    assert grid.shape == (9, 9)
    assert "Tree" in set(np.unique(grid))


def test_empty_table_with_class_still_uses_default():
    empty = gpd.GeoDataFrame(
        columns=["class", "geometry"], geometry="geometry", crs="EPSG:4326")
    grid = create_land_cover_grid_from_gdf_polygon(
        empty, 50.0, "OpenStreetMap", RECT, detect_ocean=False, land_polygon=None)
    assert grid.shape == (9, 9)
    assert set(np.unique(grid)) == {"Developed space"}
