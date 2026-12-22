"""V88 (ADR 0088): download_file success and retry logs honor quiet."""
import gzip
import json
import logging

import voxcity.downloader.mbfp as mbfp
import voxcity.downloader.utils as utils
import voxcity.generator.grids as grids
from voxcity.downloader.utils import download_file


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]

_FEATURE = {
    "type": "Feature",
    "properties": {},
    "geometry": {
        "type": "Polygon",
        "coordinates": [[
            [139.771, 35.647], [139.772, 35.647],
            [139.772, 35.648], [139.771, 35.648],
            [139.771, 35.647],
        ]],
    },
}
_GZ = gzip.compress((json.dumps(_FEATURE) + "\n").encode())
_CSV = b"Location,QuadKey,Url,Size\nJapan,133002112,https://example.test/tile.gz,1\n"
_SUCCESS = "File downloaded successfully"


class _FakeResp:
    def __init__(self, body, status=200):
        self.status_code = status
        self._body = body
        self.content = body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise utils.requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size=8192):
        yield self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _fake_get(url, *args, **kwargs):
    if "dataset-links.csv" in str(url):
        return _FakeResp(_CSV)
    return _FakeResp(_GZ)


def _stub_mbfp_network(monkeypatch):
    monkeypatch.setattr(utils.requests, "get", _fake_get)
    monkeypatch.setattr(
        mbfp, "find_row_for_location",
        lambda *a, **k: {
            "Location": "Japan",
            "QuadKey": "133002112",
            "Url": "https://example.test/tile.gz",
        },
    )


def test_download_file_quiet_skips_success_log(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: _FakeResp(b"ok"))
    dest = tmp_path / "file.bin"
    with caplog.at_level(logging.INFO, logger="voxcity"):
        download_file("https://example.test/file.bin", str(dest), quiet=True)
    assert dest.read_bytes() == b"ok"
    assert _SUCCESS not in caplog.text


def test_download_file_default_still_logs_success(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: _FakeResp(b"ok"))
    dest = tmp_path / "file.bin"
    with caplog.at_level(logging.INFO, logger="voxcity"):
        download_file("https://example.test/file.bin", str(dest))
    assert _SUCCESS in caplog.text


def test_mbfp_quiet_skips_download_success_log(monkeypatch, tmp_path, caplog):
    _stub_mbfp_network(monkeypatch)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        gdf = mbfp.get_mbfp_gdf(
            str(tmp_path), RECT, quiet=True, use_download_cache=False)
    assert len(gdf) == 1
    assert _SUCCESS not in caplog.text


def test_mbfp_building_grid_quiet_skips_download_success_log(
        monkeypatch, tmp_path, caplog):
    _stub_mbfp_network(monkeypatch)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        height, _, _, filtered = grids.get_building_height_grid(
            RECT, 50.0, "Microsoft Building Footprints", str(tmp_path),
            gridvis=False, quiet=True, use_download_cache=False)
    assert len(filtered) == 1
    assert _SUCCESS not in caplog.text
    assert "Creating Building Height grid" not in caplog.text
