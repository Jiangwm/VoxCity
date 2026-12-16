"""Too few rectangle vertices give a clear InvalidRectangleError (ADR 0030).

It subclasses both ValueError and TypeError, so callers that caught the old
TypeError ("'NoneType' object is not subscriptable") keep working.
"""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point, box

from voxcity.geoprocessor.raster.core import (
    InvalidRectangleError, require_cell_center_coords, require_grid_geometry)

THREE = [(139.0, 35.0), (139.0, 35.001), (139.001, 35.001)]
RECT = THREE + [(139.001, 35.0)]


def _bgdf():
    return gpd.GeoDataFrame({"id": [1], "height": [10.0], "min_height": [0.0], "is_inner": [False]},
                            geometry=[box(139.0002, 35.0002, 139.0005, 35.0005)], crs="EPSG:4326")


@pytest.mark.parametrize("verts", [THREE, [], None])
def test_require_helpers_raise(verts):
    with pytest.raises(InvalidRectangleError, match="at least 4"):
        require_grid_geometry(verts, 5.0)
    with pytest.raises(InvalidRectangleError):
        require_cell_center_coords(verts, 5.0)


def test_error_is_value_and_type_error():
    assert issubclass(InvalidRectangleError, ValueError)
    assert issubclass(InvalidRectangleError, TypeError)


def test_require_helpers_pass_through_valid_rectangle():
    from voxcity.geoprocessor.raster.core import compute_cell_center_coords, compute_grid_geometry

    g = require_grid_geometry(RECT, 5.0)
    assert g["grid_size"] == compute_grid_geometry(RECT, 5.0)["grid_size"]
    cc = require_cell_center_coords(RECT, 5.0)
    np.testing.assert_array_equal(cc["lons"], compute_cell_center_coords(RECT, 5.0)["lons"])


def test_building_grid_rejects_three_vertices():
    from voxcity.geoprocessor.raster.buildings import create_building_height_grid_from_gdf_polygon

    with pytest.raises(InvalidRectangleError):
        create_building_height_grid_from_gdf_polygon(_bgdf(), 5.0, THREE)


def test_land_cover_grid_rejects_three_vertices():
    from voxcity.geoprocessor.raster.landcover import create_land_cover_grid_from_gdf_polygon

    gdf = gpd.GeoDataFrame({"class": ["Tree"]}, geometry=[box(139.0, 35.0, 139.001, 35.001)], crs="EPSG:4326")
    with pytest.raises(InvalidRectangleError):
        create_land_cover_grid_from_gdf_polygon(gdf, 5.0, "OpenStreetMap", THREE, detect_ocean=False)


def test_canopy_grid_rejects_three_vertices():
    from voxcity.geoprocessor.raster.canopy import create_canopy_grids_from_tree_gdf

    gdf = gpd.GeoDataFrame({"top_height": [10.0], "bottom_height": [2.0], "crown_diameter": [6.0]},
                           geometry=[Point(139.0005, 35.0005)], crs="EPSG:4326")
    with pytest.raises(InvalidRectangleError):
        create_canopy_grids_from_tree_gdf(gdf, 5.0, THREE)
