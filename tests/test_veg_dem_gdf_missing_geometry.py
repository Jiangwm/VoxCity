"""V107 (ADR 0107): vegetation and DEM GDF rasterization require a geometry column."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.raster.canopy import (
    create_dem_grid_from_gdf_polygon,
    create_vegetation_height_grid_from_gdf_polygon,
)


RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]
POLY = box(139.7710, 35.6470, 139.7730, 35.6490)


def test_vegetation_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"height": [8.0]})
    with pytest.raises(ValueError, match="geometry"):
        create_vegetation_height_grid_from_gdf_polygon(gdf, 50.0, RECT)


def test_vegetation_none_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        create_vegetation_height_grid_from_gdf_polygon(None, 50.0, RECT)


def test_dem_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"elevation": [3.0]})
    with pytest.raises(ValueError, match="geometry"):
        create_dem_grid_from_gdf_polygon(gdf, 50.0, RECT)


def test_vegetation_with_geometry_still_rasterizes():
    gdf = gpd.GeoDataFrame({"height": [8.0], "geometry": [POLY]}, crs="EPSG:4326")
    grid = create_vegetation_height_grid_from_gdf_polygon(gdf, 50.0, RECT)
    assert grid.shape == (9, 9)
    assert float(np.max(grid)) == 8.0


def test_dem_with_geometry_still_rasterizes():
    gdf = gpd.GeoDataFrame({"elevation": [3.0], "geometry": [POLY]}, crs="EPSG:4326")
    grid = create_dem_grid_from_gdf_polygon(gdf, 50.0, RECT)
    assert grid.shape == (9, 9)
    assert float(np.max(grid)) == 3.0


def test_empty_terrain_without_geometry_still_returns_flat_dem():
    empty = gpd.GeoDataFrame(columns=["elevation"])
    grid = create_dem_grid_from_gdf_polygon(empty, 50.0, RECT)
    assert grid.shape == (9, 9)
    assert float(np.max(grid)) == 0.0
