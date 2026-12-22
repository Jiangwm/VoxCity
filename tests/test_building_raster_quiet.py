"""V83 (ADR 0083): building rasterizer missing-height log honors quiet."""
import logging

import geopandas as gpd
from shapely.geometry import Polygon

import voxcity.generator.grids as grids
from voxcity.geoprocessor.raster.buildings import (
    create_building_height_grid_from_gdf_polygon,
)


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]

_BUILDING = gpd.GeoDataFrame(
    {
        "id": [1],
        "height": [12.0],
        "min_height": [0.0],
        "geometry": [Polygon([
            (139.771, 35.647), (139.772, 35.647),
            (139.772, 35.648), (139.771, 35.648),
        ])],
    },
    geometry="geometry",
    crs="EPSG:4326",
)

_MISSING = "did not have height data"


def test_rasterizer_quiet_skips_missing_height_log(caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        create_building_height_grid_from_gdf_polygon(
            _BUILDING, 50.0, RECT, quiet=True)
    assert _MISSING not in caplog.text


def test_rasterizer_default_still_logs_missing_height(caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        create_building_height_grid_from_gdf_polygon(_BUILDING, 50.0, RECT)
    assert _MISSING in caplog.text


def test_building_grid_quiet_skips_missing_height_log(tmp_path, caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, _ = grids.get_building_height_grid(
            RECT, 50.0, "GeoDataFrame", str(tmp_path),
            building_gdf=_BUILDING, gridvis=False, quiet=True)
    assert float(height.max()) == 12.0
    assert _MISSING not in caplog.text
    assert "Creating Building Height grid" not in caplog.text
