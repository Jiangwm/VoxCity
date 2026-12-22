"""V71 (ADR 0071): CityGML loader progress honors quiet."""
from pathlib import Path

import numpy as np

import voxcity.generator.api as api
from voxcity.downloader.citygml import load_buid_dem_veg_from_citygml


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_citygml_dir(tmp_path):
    root = Path(tmp_path) / "plateau"
    (root / "udx" / "bldg").mkdir(parents=True)
    return root


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml_grids(monkeypatch):
    shape = (9, 9)
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_loader_quiet_skips_progress_prints(tmp_path, capsys):
    root = _empty_citygml_dir(tmp_path)
    load_buid_dem_veg_from_citygml(
        citygml_path=str(root), rectangle_vertices=RECT, quiet=True)
    captured = capsys.readouterr()
    assert "Found 0 CityGML files to process" not in captured.out
    assert "Processing files" not in captured.out
    assert "Processing files" not in captured.err


def test_citygml_loader_default_still_prints_progress(tmp_path, capsys):
    root = _empty_citygml_dir(tmp_path)
    load_buid_dem_veg_from_citygml(
        citygml_path=str(root), rectangle_vertices=RECT)
    captured = capsys.readouterr()
    assert "Found 0 CityGML files to process" in captured.out
    assert "Processing files" in captured.err or "Processing files" in captured.out


def test_citygml_generator_quiet_skips_loader_progress(monkeypatch, tmp_path, capsys):
    _stub_citygml_grids(monkeypatch)
    root = _empty_citygml_dir(tmp_path)
    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 50.0, citygml_path=str(root),
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True, output_dir=str(tmp_path / "out"))
    captured = capsys.readouterr()
    assert "Found 0 CityGML files to process" not in captured.out
    assert "Processing files" not in captured.out
    assert "Processing files" not in captured.err
