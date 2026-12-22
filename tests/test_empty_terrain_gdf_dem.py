"""V97 (ADR 0097): missing terrain yields a flat DEM of the model shape."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point, box

import voxcity.generator.api as api
from voxcity.geoprocessor.raster.canopy import create_dem_grid_from_gdf_polygon
from voxcity.geoprocessor.raster.core import compute_grid_shape


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
MESH = 50.0


def _empty_terrain():
    return gpd.GeoDataFrame(
        columns=["elevation", "geometry"], geometry="geometry", crs="EPSG:4326")


def _empty_buildings():
    return gpd.GeoDataFrame(
        {"height": [], "geometry": []}, geometry="geometry", crs="EPSG:4326")


def _tokyo_buildings():
    return gpd.GeoDataFrame(
        {
            "height": [12.0],
            "min_height": [0.0],
            "id": [1],
            "geometry": [box(139.771, 35.647, 139.772, 35.648)],
        },
        crs="EPSG:4326",
    )


def test_none_terrain_returns_zero_dem_of_model_shape():
    grid = create_dem_grid_from_gdf_polygon(None, MESH, RECT)
    shape = compute_grid_shape(RECT, MESH)
    assert grid.shape == shape
    assert float(np.max(grid)) == 0.0
    assert np.isfinite(grid).all()


def test_empty_terrain_returns_zero_dem_of_model_shape():
    grid = create_dem_grid_from_gdf_polygon(_empty_terrain(), MESH, RECT)
    shape = compute_grid_shape(RECT, MESH)
    assert grid.shape == shape
    assert float(np.max(grid)) == 0.0
    assert np.isfinite(grid).all()


def test_all_nan_terrain_elevations_raise():
    terrain = gpd.GeoDataFrame(
        {"elevation": [np.nan]},
        geometry=[Point(139.7725, 35.648)],
        crs="EPSG:4326",
    )
    with pytest.raises(ValueError, match="no finite elevation"):
        create_dem_grid_from_gdf_polygon(terrain, MESH, RECT)


def test_get_voxcity_empty_terrain_gdf_builds_flat_dem(monkeypatch):
    import voxcity.generator.pipeline as pipeline

    shape = compute_grid_shape(RECT, MESH)
    monkeypatch.setattr(
        pipeline, "get_land_cover_grid", lambda *a, **k: np.zeros(shape, dtype=int))
    city = api.get_voxcity(
        RECT, MESH,
        building_source="GeoDataFrame",
        building_gdf=_empty_buildings(),
        building_complementary_source="None",
        land_cover_source="OpenStreetMap",
        canopy_height_source="Static",
        dem_source="COPERNICUS",
        terrain_gdf=_empty_terrain(),
        save_voxcity_data=False,
        quiet=True,
        gridvis=False,
        print_class_info=False,
        detect_ocean=False,
        parallel_download=False,
    )
    assert city.dem.elevation.shape == shape
    assert float(np.max(city.dem.elevation)) == 0.0
    assert np.isfinite(city.dem.elevation).all()


def test_citygml_missing_terrain_builds_flat_dem(monkeypatch):
    shape = compute_grid_shape(RECT, MESH)
    monkeypatch.setattr(
        api, "load_buid_dem_veg_from_citygml",
        lambda **kwargs: (_tokyo_buildings(), None, None),
    )
    monkeypatch.setattr(
        api, "get_land_cover_grid", lambda *a, **k: np.zeros(shape, dtype=int))
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", MESH,
        citygml_path="/tmp/fake.gml",
        save_voxcity_data=False,
        quiet=True,
        gridvis=False,
        print_class_info=False,
        detect_ocean=False,
    )
    assert city.dem.elevation.shape == shape
    assert float(np.max(city.dem.elevation)) == 0.0
    assert np.isfinite(city.dem.elevation).all()
