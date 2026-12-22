"""V93 (ADR 0093): empty tree GeoDataFrame canopy is a zero grid of the model shape."""
import geopandas as gpd
import numpy as np

import voxcity.generator.api as api
import voxcity.generator.grids as grids
from voxcity.geoprocessor.raster.core import compute_grid_shape


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
MESH = 50.0


def _empty_trees():
    return gpd.GeoDataFrame(
        {
            "tree_id": [],
            "top_height": [],
            "bottom_height": [],
            "crown_diameter": [],
            "geometry": [],
        },
        geometry="geometry",
        crs="EPSG:4326",
    )


def _empty_buildings():
    return gpd.GeoDataFrame(
        {"height": [], "geometry": []}, geometry="geometry", crs="EPSG:4326")


def _tree_land_cover(shape):
    # OpenStreetMap class 10 is Tree; Static canopy then uses 10 m.
    return np.full(shape, 10, dtype=int)


def test_empty_tree_gdf_canopy_grid_matches_model_shape(tmp_path):
    top, bottom = grids.get_canopy_height_grid(
        RECT, MESH, "GeoDataFrame", str(tmp_path),
        tree_gdf=_empty_trees(), gridvis=False, quiet=True)
    shape = compute_grid_shape(RECT, MESH)
    assert top.shape == shape
    assert bottom.shape == shape
    assert float(np.max(top)) == 0.0


def _stub_land_and_dem(monkeypatch, land_cover):
    import voxcity.generator.pipeline as pipeline
    monkeypatch.setattr(
        pipeline, "get_land_cover_grid", lambda *a, **k: land_cover)


def _generate(parallel):
    return api.get_voxcity(
        RECT, MESH,
        building_source="GeoDataFrame",
        building_gdf=_empty_buildings(),
        building_complementary_source="None",
        land_cover_source="OpenStreetMap",
        canopy_height_source="GeoDataFrame",
        tree_gdf=_empty_trees(),
        dem_source="Flat",
        save_voxcity_data=False,
        quiet=True,
        gridvis=False,
        print_class_info=False,
        detect_ocean=False,
        parallel_download=parallel,
    )


def test_sequential_empty_tree_gdf_builds_zero_canopy(monkeypatch):
    shape = compute_grid_shape(RECT, MESH)
    _stub_land_and_dem(monkeypatch, _tree_land_cover(shape))
    city = _generate(parallel=False)
    assert city.tree_canopy.top.shape == shape
    assert float(np.max(city.tree_canopy.top)) == 0.0


def test_parallel_empty_tree_gdf_does_not_become_static_canopy(monkeypatch):
    shape = compute_grid_shape(RECT, MESH)
    _stub_land_and_dem(monkeypatch, _tree_land_cover(shape))
    city = _generate(parallel=True)
    assert city.tree_canopy.top.shape == shape
    assert float(np.max(city.tree_canopy.top)) == 0.0
