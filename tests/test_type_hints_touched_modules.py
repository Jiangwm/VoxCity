"""Annotations added on the optimize branch must resolve (typing.get_type_hints)."""
import typing

import pytest

from voxcity.exporter import obj
from voxcity.geoprocessor import network, overlap
from voxcity.geoprocessor.raster import buildings_precise, canopy, export

_FUNCS = [
    (overlap, "_row_scalars"),
    (overlap, "process_building_footprints_by_overlap"),
    (export, "_boxes"),
    (export, "grid_to_geodataframe"),
    (export, "grid_to_point_geodataframe"),
    (canopy, "_cell_center_points"),
    (canopy, "_ensure_active_geometry"),
    (canopy, "create_vegetation_height_grid_from_gdf_polygon"),
    (canopy, "create_dem_grid_from_gdf_polygon"),
    (canopy, "_rasterize_point_crowns"),
    (canopy, "create_canopy_grids_from_tree_gdf"),
    (buildings_precise, "_build_cell_polygons"),
    (obj, "_greedy_rectangles"),
    (network, "interpolate_points_along_line"),
    (network, "_wgs84_mercator_transformers"),
    (network, "_interpolate_points_along_line_legacy"),
]


@pytest.mark.parametrize("mod,name", _FUNCS, ids=[f"{m.__name__}.{n}" for m, n in _FUNCS])
def test_annotations_resolve(mod, name):
    fn = getattr(mod, name)
    hints = typing.get_type_hints(fn, globalns={**vars(mod), "pd": __import__("pandas"),
                                                "gpd": __import__("geopandas")})
    assert "return" in hints
