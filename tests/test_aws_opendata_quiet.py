"""V91 (ADR 0091): AWS Open Data no-tile progress logs honor quiet."""
import logging
from unittest.mock import patch

import geopandas as gpd
import numpy as np

import voxcity.downloader.aws_opendata as aod
import voxcity.generator.grids as grids
from voxcity.geoprocessor.raster.core import compute_grid_shape


RECT = [(0.0, 0.0), (0.0, 0.001), (0.001, 0.001), (0.001, 0.0)]
_NO_TILES = "no tiles cover this area"
CHMV2 = "High Resolution 1m Global Canopy Height Maps v2"


def _empty_land_cover():
    return gpd.GeoDataFrame(
        {"class": [], "geometry": []}, geometry="geometry", crs="EPSG:4326")


def test_esa_worldcover_quiet_skips_no_tile_log(tmp_path, caplog):
    with patch("voxcity.downloader.aws_opendata.worldcover_tile_urls", return_value=[]):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            assert aod.fetch_esa_worldcover(RECT, str(tmp_path), quiet=True) is None
    assert _NO_TILES not in caplog.text


def test_esa_worldcover_default_still_logs_no_tiles(tmp_path, caplog):
    with patch("voxcity.downloader.aws_opendata.worldcover_tile_urls", return_value=[]):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            assert aod.fetch_esa_worldcover(RECT, str(tmp_path)) is None
    assert _NO_TILES in caplog.text


def test_esa_worldcover_grid_quiet_skips_no_tile_log(tmp_path, caplog):
    with patch("voxcity.downloader.aws_opendata.worldcover_tile_urls", return_value=[]), \
         patch("voxcity.generator.grids.load_land_cover_gdf_from_osm",
               return_value=_empty_land_cover()):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            grids.get_land_cover_grid(
                RECT, 50.0, "ESA WorldCover", str(tmp_path),
                gridvis=False, quiet=True)
    assert _NO_TILES not in caplog.text
    assert "Creating Land Use Land Cover grid" not in caplog.text


def test_chmv2_grid_quiet_skips_no_tile_log(tmp_path, caplog):
    shape = compute_grid_shape(RECT, 50.0)
    land_cover = np.zeros(shape, dtype=int)
    with patch("voxcity.downloader.aws_opendata.chmv2_tile_urls", return_value=[]):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            top, _ = grids.get_canopy_height_grid(
                RECT, 50.0, CHMV2, str(tmp_path), gridvis=False, quiet=True,
                land_cover_like=land_cover, land_cover_source="OpenStreetMap")
    assert top.shape == shape
    assert _NO_TILES not in caplog.text


def test_copernicus_dem_grid_quiet_skips_no_tile_log(tmp_path, caplog):
    with patch("voxcity.downloader.aws_opendata.copernicus_tile_urls", return_value=[]), \
         patch("voxcity.downloader.fabdem.fetch_fabdem", return_value=None):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            grid = grids.get_dem_grid(
                RECT, 50.0, "COPERNICUS", str(tmp_path),
                gridvis=False, quiet=True)
    assert grid.shape == compute_grid_shape(RECT, 50.0)
    assert _NO_TILES not in caplog.text


def test_usgs_dem_grid_quiet_skips_no_tile_log(tmp_path, caplog):
    with patch("voxcity.downloader.aws_opendata.usgs_3dep_10m_tile_urls", return_value=[]), \
         patch("voxcity.downloader.fabdem.fetch_fabdem", return_value=None), \
         patch("voxcity.downloader.aws_opendata.copernicus_tile_urls", return_value=[]):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            grid = grids.get_dem_grid(
                RECT, 50.0, "USGS 3DEP 10m", str(tmp_path),
                gridvis=False, quiet=True)
    assert grid.shape == compute_grid_shape(RECT, 50.0)
    assert _NO_TILES not in caplog.text
