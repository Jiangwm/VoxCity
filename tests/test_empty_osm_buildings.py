"""V75 (ADR 0075): empty OSM building download keeps a geometry column."""
import numpy as np

import voxcity.downloader.osm as osm
import voxcity.generator.grids as grids


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def test_empty_osm_building_loader_has_geometry_and_height(monkeypatch):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: {"elements": []})
    gdf = osm.load_gdf_from_openstreetmap(RECT, use_download_cache=False)
    assert len(gdf) == 0
    assert "geometry" in gdf.columns
    assert "height" in gdf.columns
    assert gdf.crs.to_epsg() == 4326
    assert gdf.geometry.name == "geometry"


def test_empty_osm_building_grid_is_zeros(monkeypatch, tmp_path):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: {"elements": []})
    height, min_height, building_id, filtered = grids.get_building_height_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True, use_download_cache=False)
    assert height.shape == (9, 9)
    assert float(np.max(height)) == 0.0
    assert min_height.shape == height.shape
    assert building_id.shape == height.shape
    assert len(filtered) == 0
