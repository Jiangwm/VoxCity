"""V85 (ADR 0085): GeoPackage opening log honors quiet."""
import logging

import geopandas as gpd
from shapely.geometry import Polygon

import voxcity.generator.grids as grids
from voxcity.geoprocessor.io import get_gdf_from_gpkg


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _write_building_gpkg(path):
    gdf = gpd.GeoDataFrame(
        {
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
    gdf.to_file(path, driver="GPKG")


def test_gpkg_quiet_skips_opening_log(tmp_path, caplog):
    path = tmp_path / "buildings.gpkg"
    _write_building_gpkg(path)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        gdf = get_gdf_from_gpkg(str(path), RECT, quiet=True)
    assert len(gdf) == 1
    assert "Opening GPKG file" not in caplog.text


def test_gpkg_default_still_logs_opening(tmp_path, caplog):
    path = tmp_path / "buildings.gpkg"
    _write_building_gpkg(path)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        get_gdf_from_gpkg(str(path), RECT)
    assert "Opening GPKG file" in caplog.text


def test_local_building_grid_quiet_skips_gpkg_log(tmp_path, caplog):
    path = tmp_path / "buildings.gpkg"
    _write_building_gpkg(path)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, _ = grids.get_building_height_grid(
            RECT, 50.0, "Local file", str(tmp_path / "out"),
            building_path=str(path), gridvis=False, quiet=True)
    assert float(height.max()) == 12.0
    assert "Opening GPKG file" not in caplog.text
