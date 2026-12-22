"""V77 (ADR 0077): missing EUBUCCO/GBA coverage yields an empty building grid."""
import geopandas as gpd
import numpy as np

import voxcity.generator.grids as grids


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _one_building():
    from shapely.geometry import box
    return gpd.GeoDataFrame(
        {"id": [0], "height": [12.0], "min_height": [0.0]},
        geometry=[box(139.771, 35.647, 139.773, 35.649)],
        crs="EPSG:4326",
    )


def test_eubucco_none_building_grid_is_zeros(monkeypatch, tmp_path):
    monkeypatch.setattr(grids, "load_gdf_from_eubucco", lambda *a, **k: None)
    height, min_height, building_id, filtered = grids.get_building_height_grid(
        RECT, 50.0, "EUBUCCO v0.1", str(tmp_path),
        gridvis=False, quiet=True, use_download_cache=False)
    assert height.shape == (9, 9)
    assert float(np.max(height)) == 0.0
    assert min_height.shape == height.shape
    assert building_id.shape == height.shape
    assert len(filtered) == 0
    assert "geometry" in filtered.columns


def test_gba_none_building_grid_is_zeros(monkeypatch, tmp_path):
    monkeypatch.setattr(grids, "load_gdf_from_gba", lambda *a, **k: None)
    height, min_height, building_id, filtered = grids.get_building_height_grid(
        RECT, 50.0, "GBA", str(tmp_path),
        gridvis=False, quiet=True, use_download_cache=False)
    assert height.shape == (9, 9)
    assert float(np.max(height)) == 0.0
    assert len(filtered) == 0


def test_gba_none_complement_keeps_base_buildings(monkeypatch, tmp_path):
    monkeypatch.setattr(grids, "load_gdf_from_openstreetmap",
                        lambda *a, **k: _one_building())
    monkeypatch.setattr(grids, "load_gdf_from_gba", lambda *a, **k: None)
    height, _, _, filtered = grids.get_building_height_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True, use_download_cache=False,
        building_complementary_source="GBA")
    assert float(np.max(height)) == 12.0
    assert len(filtered) == 1
