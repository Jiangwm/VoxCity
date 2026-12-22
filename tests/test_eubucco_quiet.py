"""V80 (ADR 0080): EUBUCCO import logging and quiet uncovered-area logs."""
import logging
import subprocess
import sys

import voxcity.downloader.eubucco as eubucco
import voxcity.generator.grids as grids


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def test_eubucco_import_does_not_configure_root_logging():
    script = (
        "import logging\n"
        "before = list(logging.getLogger().handlers)\n"
        "level = logging.getLogger().level\n"
        "import voxcity.downloader.eubucco\n"
        "after = list(logging.getLogger().handlers)\n"
        "assert after == before, after\n"
        "assert logging.getLogger().level == level\n"
    )
    subprocess.check_call([sys.executable, "-c", script])


def test_eubucco_uncovered_quiet_skips_error(monkeypatch, caplog, tmp_path):
    monkeypatch.setattr(eubucco, "populate_country_links", lambda: None)
    eubucco.country_links.clear()
    with caplog.at_level(logging.ERROR):
        gdf = eubucco.load_gdf_from_eubucco(
            RECT, str(tmp_path), quiet=True, use_download_cache=False)
    assert gdf is None
    assert "does not have data in EUBUCCO" not in caplog.text


def test_eubucco_uncovered_default_still_logs(monkeypatch, caplog, tmp_path):
    monkeypatch.setattr(eubucco, "populate_country_links", lambda: None)
    eubucco.country_links.clear()
    with caplog.at_level(logging.ERROR):
        gdf = eubucco.load_gdf_from_eubucco(
            RECT, str(tmp_path), use_download_cache=False)
    assert gdf is None
    assert "does not have data in EUBUCCO" in caplog.text


def test_eubucco_quiet_grid_skips_uncovered_error(monkeypatch, caplog, tmp_path):
    monkeypatch.setattr(eubucco, "populate_country_links", lambda: None)
    eubucco.country_links.clear()
    with caplog.at_level(logging.ERROR):
        height, _, _, filtered = grids.get_building_height_grid(
            RECT, 50.0, "EUBUCCO v0.1", str(tmp_path),
            gridvis=False, quiet=True, use_download_cache=False)
    assert float(height.max()) == 0.0
    assert len(filtered) == 0
    assert "does not have data in EUBUCCO" not in caplog.text
