"""V74 (ADR 0074): empty Microsoft footprints keep a height column."""
import numpy as np
import pandas as pd

import voxcity.downloader.mbfp as mbfp
import voxcity.generator.grids as grids


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _stub_empty_mbfp(monkeypatch):
    monkeypatch.setattr(
        mbfp, "get_geojson_links",
        lambda output_dir, quiet=False: pd.DataFrame(columns=["Location", "QuadKey", "Url"]),
    )
    monkeypatch.setattr(mbfp, "find_row_for_location", lambda *a, **k: None)


def test_empty_mbfp_loader_has_height_column(monkeypatch, tmp_path):
    _stub_empty_mbfp(monkeypatch)
    gdf = mbfp.get_mbfp_gdf(
        str(tmp_path), RECT, quiet=True, use_download_cache=False)
    assert len(gdf) == 0
    assert "height" in gdf.columns
    assert "id" in gdf.columns


def test_empty_mbfp_building_grid_is_zeros(monkeypatch, tmp_path):
    _stub_empty_mbfp(monkeypatch)
    height, min_height, building_id, filtered = grids.get_building_height_grid(
        RECT, 50.0, "Microsoft Building Footprints", str(tmp_path),
        gridvis=False, quiet=True, use_download_cache=False)
    assert height.shape == (9, 9)
    assert float(np.max(height)) == 0.0
    assert min_height.shape == height.shape
    assert building_id.shape == height.shape
