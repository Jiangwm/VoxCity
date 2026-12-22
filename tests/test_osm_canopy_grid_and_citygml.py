"""V65 (ADR 0065): OpenStreetMap canopy is built from OSM trees, not Static zeros."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point

import voxcity.generator.api as api
import voxcity.generator.grids as grids

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _tree_gdf():
    return gpd.GeoDataFrame(
        {
            "top_height": [12.0],
            "bottom_height": [4.0],
            "crown_diameter": [6.0],
        },
        geometry=[Point(139.7725, 35.648)],
        crs="EPSG:4326",
    )


def test_osm_canopy_grid_uses_downloaded_trees(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: _tree_gdf(),
    )
    top, bottom = grids.get_canopy_height_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True)
    assert top.shape == (9, 9)
    assert float(np.max(top)) == pytest.approx(12.0)
    assert float(np.max(bottom)) == pytest.approx(4.0)


def test_osm_canopy_grid_empty_trees_returns_zeros(monkeypatch, tmp_path):
    empty = gpd.GeoDataFrame(
        {"top_height": [], "bottom_height": [], "crown_diameter": []},
        geometry=[],
        crs="EPSG:4326",
    )
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: empty,
    )
    top, bottom = grids.get_canopy_height_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True)
    assert top.shape == (9, 9)
    assert float(np.max(top)) == 0.0
    assert bottom.shape == top.shape


def test_osm_canopy_grid_quiet_skips_download_print(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: _tree_gdf(),
    )
    grids.get_canopy_height_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True)
    assert "Downloading tree data from OpenStreetMap" not in capsys.readouterr().out


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml(monkeypatch):
    shape = (9, 9)
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (None, None, None))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_osm_canopy_uses_downloaded_trees(monkeypatch):
    _stub_citygml(monkeypatch)
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: _tree_gdf(),
    )
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "OpenStreetMap", 50.0,
        citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True, mask_canopy_under_buildings=False)
    assert float(np.max(city.tree_canopy.top)) == pytest.approx(12.0)
    assert "tree_gdf" in city.extras
    assert len(city.extras["tree_gdf"]) == 1
    assert float(city.extras["tree_gdf"].iloc[0]["top_height"]) == 12.0


def test_citygml_static_canopy_does_not_keep_previous_osm_trees(monkeypatch):
    _stub_citygml(monkeypatch)
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: _tree_gdf(),
    )
    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "OpenStreetMap", 50.0,
        citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True, mask_canopy_under_buildings=False)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 50.0,
        citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True)
    assert "tree_gdf" not in city.extras
