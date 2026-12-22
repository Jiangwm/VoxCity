"""V89 (ADR 0089): download-cache progress logs honor quiet."""
import logging

import voxcity.downloader.osm as osm
import voxcity.generator.grids as grids
from tests.test_download_cache import _one_building_payload
from voxcity.utils import cache as cache_mod


RECT = [(0.0, 0.0), (0.0, 0.001), (0.001, 0.001), (0.001, 0.0)]
_CACHED = "Using cached"
_EMPTY = "Not caching empty"


def test_cache_hit_quiet_skips_log(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("VOXCITY_CACHE_DIR", str(tmp_path))

    @cache_mod.cached_download
    def fake_download(rectangle_vertices=None, quiet=False):
        return {"data": 1}

    fake_download(RECT, quiet=True)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        assert fake_download(RECT, quiet=True) == {"data": 1}
    assert _CACHED not in caplog.text


def test_cache_hit_default_still_logs(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("VOXCITY_CACHE_DIR", str(tmp_path))

    @cache_mod.cached_download
    def fake_download(rectangle_vertices=None, quiet=False):
        return {"data": 1}

    fake_download(RECT)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        fake_download(RECT)
    assert _CACHED in caplog.text


def test_empty_cache_skip_quiet_skips_log(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("VOXCITY_CACHE_DIR", str(tmp_path))

    @cache_mod.cached_download
    def fake_download(rectangle_vertices=None, quiet=False):
        return []

    with caplog.at_level(logging.INFO, logger="voxcity"):
        fake_download(RECT, quiet=True)
    assert _EMPTY not in caplog.text


def test_osm_building_grid_quiet_skips_cache_hit_log(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("VOXCITY_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(
        osm, "_fetch_overpass_with_retry",
        lambda *a, **k: _one_building_payload())
    grids.get_building_height_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path / "out"),
        gridvis=False, quiet=True)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, filtered = grids.get_building_height_grid(
            RECT, 50.0, "OpenStreetMap", str(tmp_path / "out"),
            gridvis=False, quiet=True)
    assert len(filtered) == 1
    assert float(height.max()) == 12.0
    assert _CACHED not in caplog.text
    assert "Creating Building Height grid" not in caplog.text
