"""V86 (ADR 0086): complementary building-height assignment logs honor quiet."""
import logging

import geopandas as gpd
from shapely.geometry import Polygon

import voxcity.generator.grids as grids
from voxcity.geoprocessor.heights import (
    complement_building_heights_from_gdf,
    extract_building_heights_from_gdf,
)
from voxcity.geoprocessor.raster.buildings import (
    create_building_height_grid_from_gdf_polygon,
)


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _poly():
    return Polygon([
        (139.771, 35.647), (139.772, 35.647),
        (139.772, 35.648), (139.771, 35.648),
    ])


_BASE = gpd.GeoDataFrame(
    {"id": [1], "height": [0.0], "min_height": [0.0], "geometry": [_poly()]},
    geometry="geometry",
    crs="EPSG:4326",
)
_COMP = gpd.GeoDataFrame(
    {"id": [2], "height": [15.0], "min_height": [0.0], "geometry": [_poly()]},
    geometry="geometry",
    crs="EPSG:4326",
)

_ASSIGNED = "values from the complementary source were assigned"
_COMPLEMENT_ASSIGNED = "values from complementary data were assigned"


def test_extract_quiet_skips_assignment_logs(caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        result = extract_building_heights_from_gdf(_BASE.copy(), _COMP.copy(), quiet=True)
    assert float(result["height"].iloc[0]) == 15.0
    assert _ASSIGNED not in caplog.text


def test_extract_default_still_logs_assignment(caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        extract_building_heights_from_gdf(_BASE.copy(), _COMP.copy())
    assert _ASSIGNED in caplog.text


def test_complement_quiet_skips_assignment_logs(caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        result = complement_building_heights_from_gdf(_BASE.copy(), _COMP.copy(), quiet=True)
    assert float(result["height"].iloc[0]) == 15.0
    assert _COMPLEMENT_ASSIGNED not in caplog.text


def test_rasterizer_quiet_skips_complementary_assignment_logs(caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, _ = create_building_height_grid_from_gdf_polygon(
            _BASE, 50.0, RECT, gdf_comp=_COMP, quiet=True)
    assert float(height.max()) == 15.0
    assert _ASSIGNED not in caplog.text
    assert "did not have height data" not in caplog.text


def test_building_grid_quiet_skips_complementary_assignment_logs(tmp_path, caplog):
    path = tmp_path / "comp.gpkg"
    _COMP.to_file(path, driver="GPKG")
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, _ = grids.get_building_height_grid(
            RECT, 50.0, "GeoDataFrame", str(tmp_path / "out"),
            building_gdf=_BASE, gridvis=False, quiet=True,
            building_complementary_source="Local file",
            building_complementary_path=str(path))
    assert float(height.max()) == 15.0
    assert _ASSIGNED not in caplog.text
    assert "Opening GPKG file" not in caplog.text
