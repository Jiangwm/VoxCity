"""V78 (ADR 0078): CityGML vegetation is stored as tree_gdf extras."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point, box

import voxcity.generator.api as api


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _buildings():
    return gpd.GeoDataFrame(
        {"height": [20.0], "min_height": [0.0], "id": [1]},
        geometry=[box(139.7715, 35.6475, 139.772, 35.648)],
        crs="EPSG:4326",
    )


def _vegetation(height=15.0):
    return gpd.GeoDataFrame(
        {"vegetation_id": ["veg-1"], "height": [height],
         "object_type": ["SolitaryVegetationObject"]},
        geometry=[box(139.771, 35.647, 139.773, 35.649)],
        crs="EPSG:4326",
    )


def _tree_gdf():
    return gpd.GeoDataFrame(
        {"top_height": [12.0], "bottom_height": [4.0], "crown_diameter": [6.0]},
        geometry=[Point(139.7725, 35.648)],
        crs="EPSG:4326",
    )


def _stub_citygml(monkeypatch, vegetation_gdf):
    shape = (9, 9)
    buildings = _buildings()
    monkeypatch.setattr(
        api, "load_buid_dem_veg_from_citygml",
        lambda **kwargs: (buildings, None, vegetation_gdf),
    )
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), buildings),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))
    monkeypatch.setattr(
        api, "create_vegetation_height_grid_from_gdf_polygon",
        lambda *a, **k: np.full(shape, 15.0),
    )


def test_citygml_static_vegetation_is_stored_as_tree_gdf(monkeypatch):
    _stub_citygml(monkeypatch, _vegetation(15.0))
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 50.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True, mask_canopy_under_buildings=False)
    assert float(np.max(city.tree_canopy.top)) == pytest.approx(15.0)
    trees = city.extras["tree_gdf"]
    assert len(trees) == 1
    assert int(trees.iloc[0]["tree_id"]) == 1
    assert float(trees.iloc[0]["top_height"]) == pytest.approx(15.0)
    assert float(trees.iloc[0]["bottom_height"]) == pytest.approx(
        15.0 * 11.76 / 19.98)
    assert float(trees.iloc[0]["crown_diameter"]) == 0.0


def test_citygml_static_without_vegetation_has_no_tree_gdf(monkeypatch):
    _stub_citygml(monkeypatch, None)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 50.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True)
    assert "tree_gdf" not in city.extras


def test_citygml_osm_canopy_keeps_vegetation_and_osm_trees(monkeypatch):
    _stub_citygml(monkeypatch, _vegetation(15.0))
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: _tree_gdf(),
    )
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "OpenStreetMap", 50.0,
        citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True, mask_canopy_under_buildings=False)
    trees = city.extras["tree_gdf"]
    assert len(trees) == 2
    assert set(np.round(trees["top_height"].astype(float), 5)) == {15.0, 12.0}
