"""V87 (ADR 0087): GSI 3D Basic Map building-count log honors quiet."""
import logging

import voxcity.generator.grids as grids
from tests.test_downloader_gsi3d import BUILDINGS, VERTS, _write_gml
from voxcity.downloader.gsi3d import load_gdf_from_gsi3d


# Canonical [SW, NW, NE, SE] so the reorder warning does not fire.
RECT = [(139.800, 38.730), (139.800, 38.740),
        (139.810, 38.740), (139.810, 38.730)]

_COUNT = "GSI 3D Basic Map:"


def _sheet(tmp_path):
    data = tmp_path / "gsi3d"
    data.mkdir()
    _write_gml(data / "DKG3D-GML-1-BldA3d-1.xml", BUILDINGS)
    return data


def test_gsi3d_quiet_skips_building_count_log(tmp_path, caplog):
    data = _sheet(tmp_path)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        gdf = load_gdf_from_gsi3d(str(data), VERTS, quiet=True)
    assert len(gdf) == 3
    assert _COUNT not in caplog.text


def test_gsi3d_default_still_logs_building_count(tmp_path, caplog):
    data = _sheet(tmp_path)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        load_gdf_from_gsi3d(str(data), VERTS)
    assert _COUNT in caplog.text


def test_gsi3d_building_grid_quiet_skips_count_log(tmp_path, caplog):
    data = _sheet(tmp_path)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, gdf = grids.get_building_height_grid(
            RECT, 5, "GSI 3D Basic Map", str(tmp_path / "out"),
            gsi3d_path=str(data), gridvis=False, quiet=True)
    assert float(height.max()) == 28.0
    assert set(gdf["gsi_rid"]) >= {"A", "B"}
    assert _COUNT not in caplog.text
    assert "Creating Building Height grid" not in caplog.text
