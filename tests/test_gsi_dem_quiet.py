"""V82 (ADR 0082): GSI DEM download honors quiet."""
import logging
from unittest.mock import patch

import voxcity.downloader.gsi as gsi
import voxcity.generator.grids as grids
from tests.test_downloader_gsi import _txt_resp_factory


# Canonical [SW, NW, NE, SE] order over the Tsukuba tile used by GSI tests.
RECT = [(140.09, 36.21), (140.09, 36.24), (140.12, 36.24), (140.12, 36.21)]


def _patch_gsi_tiles():
    return patch("voxcity.downloader.gsi.requests.get", side_effect=_txt_resp_factory())


def test_gsi_dem_quiet_skips_write_log(tmp_path, caplog):
    out = tmp_path / "dem.tif"
    with _patch_gsi_tiles(), patch("voxcity.downloader.gsi.time.sleep"):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            gsi.save_gsi_dem_as_geotiff(RECT, str(out), sleep=0, quiet=True)
    assert out.exists()
    assert "GSI DEM: writing 5 m" not in caplog.text


def test_gsi_dem_default_still_logs_write(tmp_path, caplog):
    out = tmp_path / "dem.tif"
    with _patch_gsi_tiles(), patch("voxcity.downloader.gsi.time.sleep"):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            gsi.save_gsi_dem_as_geotiff(RECT, str(out), sleep=0)
    assert "GSI DEM: writing 5 m (z15) from dem5a/dem5b" in caplog.text


def test_gsi_dem_grid_quiet_skips_write_log(tmp_path, caplog):
    with _patch_gsi_tiles(), patch("voxcity.downloader.gsi.time.sleep"):
        with caplog.at_level(logging.INFO, logger="voxcity"):
            dem = grids.get_dem_grid(
                RECT, 50.0, "GSI DEM Japan", str(tmp_path),
                gridvis=False, quiet=True)
    assert dem.size > 0
    assert "GSI DEM: writing 5 m" not in caplog.text
    assert "Creating Digital Elevation Model" not in caplog.text
