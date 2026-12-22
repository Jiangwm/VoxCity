"""V73 (ADR 0073): MBFP and OEMJ download progress honors quiet."""
import pandas as pd

import voxcity.downloader.mbfp as mbfp
import voxcity.downloader.oemj as oemj
import voxcity.generator.grids as grids


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


class _FakeResp:
    status_code = 404
    content = b""


def _stub_mbfp_links(monkeypatch):
    monkeypatch.setattr(
        mbfp, "get_geojson_links",
        lambda output_dir, quiet=False: pd.DataFrame(columns=["Location", "QuadKey", "Url"]),
    )
    monkeypatch.setattr(mbfp, "find_row_for_location", lambda *a, **k: None)


def test_mbfp_quiet_skips_download_print(monkeypatch, tmp_path, capsys):
    _stub_mbfp_links(monkeypatch)
    mbfp.get_mbfp_gdf(str(tmp_path), RECT, quiet=True, use_download_cache=False)
    assert "Downloading geojson files" not in capsys.readouterr().out


def test_mbfp_default_still_prints_download(monkeypatch, tmp_path, capsys):
    _stub_mbfp_links(monkeypatch)
    mbfp.get_mbfp_gdf(str(tmp_path), RECT, use_download_cache=False)
    assert "Downloading geojson files" in capsys.readouterr().out


def test_mbfp_building_grid_quiet_skips_download_print(monkeypatch, tmp_path, capsys):
    _stub_mbfp_links(monkeypatch)
    try:
        grids.get_building_height_grid(
            RECT, 50.0, "Microsoft Building Footprints", str(tmp_path),
            gridvis=False, quiet=True, use_download_cache=False)
    except Exception:
        pass
    assert "Downloading geojson files" not in capsys.readouterr().out


def test_oemj_land_cover_quiet_skips_download_print(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(oemj.requests, "get", lambda *a, **k: _FakeResp())
    try:
        grids.get_land_cover_grid(
            RECT, 50.0, "OpenEarthMapJapan", str(tmp_path),
            gridvis=False, quiet=True, timeout=1)
    except Exception:
        pass
    assert "Downloading tiles" not in capsys.readouterr().out


def test_oemj_download_tiles_default_still_prints(monkeypatch, capsys):
    monkeypatch.setattr(oemj.requests, "get", lambda *a, **k: _FakeResp())
    oemj.download_tiles(RECT, 16, timeout_s=1)
    assert "Downloading tiles" in capsys.readouterr().out
