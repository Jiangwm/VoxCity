"""V76 (ADR 0076): Overture join diagnostics honor quiet."""
import geopandas as gpd
from shapely.geometry import box

import voxcity.downloader.overture as overture
import voxcity.generator.grids as grids


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _fake_overture_gdf(kind, bbox=None):
    return gpd.GeoDataFrame(
        {"id": ["a"], "height": [12.0]},
        geometry=[box(139.771, 35.647, 139.772, 35.648)],
        crs="EPSG:4326",
    )


def test_overture_loader_quiet_skips_join_prints(monkeypatch, capsys):
    monkeypatch.setattr(overture.core, "geodataframe", _fake_overture_gdf)
    gdf = overture.load_gdf_from_overture(
        RECT, use_download_cache=False, quiet=True)
    out = capsys.readouterr().out
    assert len(gdf) == 2
    assert "GDF1 columns" not in out
    assert "Combined GeoDataFrame info" not in out


def test_overture_loader_default_still_prints_join(monkeypatch, capsys):
    monkeypatch.setattr(overture.core, "geodataframe", _fake_overture_gdf)
    overture.load_gdf_from_overture(RECT, use_download_cache=False)
    out = capsys.readouterr().out
    assert "GDF1 columns" in out
    assert "Combined GeoDataFrame info" in out


def test_overture_building_grid_quiet_skips_join_prints(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(overture.core, "geodataframe", _fake_overture_gdf)
    height, _min_height, _building_id, _filtered = grids.get_building_height_grid(
        RECT, 50.0, "Overture", str(tmp_path),
        gridvis=False, quiet=True, use_download_cache=False)
    out = capsys.readouterr().out
    assert height.shape == (9, 9)
    assert float(height.max()) == 12.0
    assert "GDF1 columns" not in out
    assert "Combined GeoDataFrame info" not in out
