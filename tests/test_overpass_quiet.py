"""V90 (ADR 0090): Overpass retry and failed-attempt logs honor quiet."""
import logging

import voxcity.downloader.osm as osm
import voxcity.generator.grids as grids
from tests.test_download_cache import _one_building_payload


RECT = [(0.0, 0.0), (0.0, 0.001), (0.001, 0.001), (0.001, 0.0)]
_FAILED = "Overpass attempt failed"


class _Resp:
    def __init__(self, status, payload=None):
        self.status_code = status
        self._payload = payload or {"elements": []}
        self.headers = {"Content-Type": "application/json"}

    def json(self):
        return self._payload


def _flaky_get(url, params=None, headers=None, timeout=None):
    _flaky_get.calls += 1
    if _flaky_get.calls == 1:
        return _Resp(500)
    return _Resp(200, _one_building_payload())


def test_overpass_quiet_skips_failed_attempt_log(monkeypatch, caplog):
    _flaky_get.calls = 0
    monkeypatch.setattr(osm.requests, "get", _flaky_get)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        data = osm._fetch_overpass_with_retry(
            "[out:json];", timeout=1, initial_delay=0.0, quiet=True,
            endpoints=["https://bad.example/api", "https://ok.example/api"])
    assert data["elements"]
    assert _FAILED not in caplog.text


def test_overpass_default_still_logs_failed_attempt(monkeypatch, caplog):
    _flaky_get.calls = 0
    monkeypatch.setattr(osm.requests, "get", _flaky_get)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        osm._fetch_overpass_with_retry(
            "[out:json];", timeout=1, initial_delay=0.0,
            endpoints=["https://bad.example/api", "https://ok.example/api"])
    assert _FAILED in caplog.text


def test_osm_building_grid_quiet_skips_overpass_retry_log(
        monkeypatch, tmp_path, caplog):
    _flaky_get.calls = 0
    monkeypatch.setattr(osm.requests, "get", _flaky_get)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, filtered = grids.get_building_height_grid(
            RECT, 50.0, "OpenStreetMap", str(tmp_path),
            gridvis=False, quiet=True, use_download_cache=False)
    assert len(filtered) == 1
    assert float(height.max()) == 12.0
    assert _FAILED not in caplog.text
    assert "Creating Building Height grid" not in caplog.text
