"""V67 (ADR 0067): GeoDataFrame canopy stores tree_gdf on extras."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point, Polygon

import voxcity.generator.api as api
import voxcity.generator.grids as grids
import voxcity.generator.pipeline as pipeline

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


def _building_gdf():
    return gpd.GeoDataFrame(
        {"height": [10.0], "id": [1]},
        geometry=[Polygon([
            (139.771, 35.647), (139.771, 35.6475),
            (139.7715, 35.6475), (139.7715, 35.647),
        ])],
        crs="EPSG:4326",
    )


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


def test_geodataframe_canopy_grid_records_tree_table(tmp_path):
    tree = _tree_gdf()
    top, _bottom = grids.get_canopy_height_grid(
        RECT, 50.0, "GeoDataFrame", str(tmp_path),
        tree_gdf=tree, gridvis=False, quiet=True)
    assert float(np.max(top)) == pytest.approx(12.0)
    recorded = grids.get_last_canopy_tree_gdf()
    assert recorded is not None
    assert len(recorded) == 1
    assert float(recorded.iloc[0]["top_height"]) == 12.0


def test_get_voxcity_geodataframe_canopy_stores_tree_gdf(monkeypatch):
    monkeypatch.setattr(
        pipeline, "get_land_cover_grid",
        lambda *a, **k: np.full((9, 9), 10),
    )
    city = api.get_voxcity(
        RECT, 50.0,
        building_source="GeoDataFrame",
        land_cover_source="OpenStreetMap",
        canopy_height_source="GeoDataFrame",
        dem_source="Flat",
        building_complementary_source="None",
        building_gdf=_building_gdf(),
        tree_gdf=_tree_gdf(),
        save_voxcity_data=False,
        gridvis=False,
        quiet=True,
        parallel_download=False,
        mask_canopy_under_buildings=False,
    )
    assert float(np.max(city.tree_canopy.top)) == pytest.approx(12.0)
    assert "tree_gdf" in city.extras
    assert len(city.extras["tree_gdf"]) == 1
    assert float(city.extras["tree_gdf"].iloc[0]["top_height"]) == 12.0


def test_citygml_geodataframe_canopy_stores_tree_gdf(monkeypatch):
    _stub_citygml(monkeypatch)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "GeoDataFrame", 50.0,
        citygml_path="unused.gml",
        tree_gdf=_tree_gdf(),
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True, mask_canopy_under_buildings=False)
    assert float(np.max(city.tree_canopy.top)) == pytest.approx(12.0)
    assert "tree_gdf" in city.extras
    assert len(city.extras["tree_gdf"]) == 1
    assert float(city.extras["tree_gdf"].iloc[0]["top_height"]) == 12.0


def test_citygml_static_canopy_does_not_keep_previous_geodataframe_trees(monkeypatch):
    _stub_citygml(monkeypatch)
    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "GeoDataFrame", 50.0,
        citygml_path="unused.gml",
        tree_gdf=_tree_gdf(),
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True, mask_canopy_under_buildings=False)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 50.0,
        citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        quiet=True)
    assert "tree_gdf" not in city.extras
