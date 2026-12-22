"""V70 (ADR 0070): OSM land-cover and tree downloaders honor quiet."""
import geopandas as gpd
import numpy as np

import voxcity.downloader.osm as osm
import voxcity.generator.grids as grids
from voxcity.generator.pipeline import OSMCanopyStrategy
from voxcity.models import PipelineConfig
from voxcity.utils import cache as cache_mod


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]

_PARK_PAYLOAD = {
    "elements": [
        {"type": "node", "id": 1, "lon": 139.770, "lat": 35.646},
        {"type": "node", "id": 2, "lon": 139.775, "lat": 35.646},
        {"type": "node", "id": 3, "lon": 139.775, "lat": 35.650},
        {"type": "node", "id": 4, "lon": 139.770, "lat": 35.650},
        {"type": "way", "id": 10, "nodes": [1, 2, 3, 4, 1],
         "tags": {"leisure": "park"}},
    ]
}

_TREE_PAYLOAD = {
    "elements": [{
        "type": "node", "id": 1, "lon": 139.7725, "lat": 35.648,
        "tags": {"natural": "tree", "height": "12"},
    }]
}


def test_land_cover_loader_quiet_skips_overpass_prints(monkeypatch, capsys):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: _PARK_PAYLOAD)
    gdf = osm.load_land_cover_gdf_from_osm(
        RECT, use_download_cache=False, quiet=True)
    out = capsys.readouterr().out
    assert len(gdf) == 1
    assert "Fetching data from Overpass API" not in out
    assert "Converting data to GeoJSON format" not in out


def test_land_cover_loader_default_still_prints(monkeypatch, capsys):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: _PARK_PAYLOAD)
    osm.load_land_cover_gdf_from_osm(RECT, use_download_cache=False)
    out = capsys.readouterr().out
    assert "Fetching data from Overpass API" in out
    assert "Converting data to GeoJSON format" in out


def test_tree_loader_quiet_skips_count_print(monkeypatch, capsys):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: _TREE_PAYLOAD)
    gdf = osm.load_tree_gdf_from_osm(RECT, quiet=True)
    assert len(gdf) == 1
    assert "Downloaded 1 individual trees" not in capsys.readouterr().out


def test_tree_loader_default_still_prints_count(monkeypatch, capsys):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: _TREE_PAYLOAD)
    osm.load_tree_gdf_from_osm(RECT)
    assert "Downloaded 1 individual trees" in capsys.readouterr().out


def test_land_cover_grid_quiet_skips_downloader_prints(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: _PARK_PAYLOAD)
    grid = grids.get_land_cover_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True, detect_ocean=False,
        use_download_cache=False)
    out = capsys.readouterr().out
    assert grid.shape == (9, 9)
    assert "Fetching data from Overpass API" not in out
    assert "Converting data to GeoJSON format" not in out


def test_canopy_grid_quiet_skips_tree_count_print(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: _TREE_PAYLOAD)
    top, _bottom = grids.get_canopy_height_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True)
    out = capsys.readouterr().out
    assert float(np.max(top)) > 0
    assert "Downloaded 1 individual trees" not in out


def test_pipeline_osm_canopy_quiet_skips_tree_count_print(monkeypatch, capsys):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: _TREE_PAYLOAD)
    cfg = PipelineConfig(
        rectangle_vertices=RECT, meshsize=50.0,
        building_source="OpenStreetMap", land_cover_source="OpenStreetMap",
        canopy_height_source="OpenStreetMap", dem_source="Flat",
        output_dir=".",
    )
    OSMCanopyStrategy(cfg).build_grids(
        RECT, 50.0, np.zeros((9, 9)), ".", quiet=True, gridvis=False)
    assert "Downloaded 1 individual trees" not in capsys.readouterr().out


def test_quiet_does_not_split_land_cover_download_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("VOXCITY_CACHE_DIR", str(tmp_path))
    calls = {"n": 0}

    def fake_fetch(*_a, **_k):
        calls["n"] += 1
        return _PARK_PAYLOAD

    monkeypatch.setattr(osm, "_fetch_overpass_with_retry", fake_fetch)
    first = osm.load_land_cover_gdf_from_osm(RECT, quiet=False)
    second = osm.load_land_cover_gdf_from_osm(RECT, quiet=True)
    assert calls["n"] == 1
    assert len(first) == len(second) == 1
    assert isinstance(second, gpd.GeoDataFrame)
    # quiet is excluded from the cache key (ADR 0070).
    assert "quiet" in cache_mod._EXCLUDED_PARAMS
