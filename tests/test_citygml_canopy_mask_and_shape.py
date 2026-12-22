"""V50 (ADR 0050): CityGML honours canopy masking and target_voxel_shape."""
import geopandas as gpd
import numpy as np
from shapely.geometry import box

import voxcity.generator.api as api

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml_with_canopy(monkeypatch):
    shape = (4, 4)
    veg = gpd.GeoDataFrame(
        {"height": [10.0]},
        geometry=[box(139.771, 35.647, 139.772, 35.648)],
        crs="EPSG:4326",
    )
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (None, None, veg))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    heights = np.zeros(shape)
    heights[1, 1] = 8.0
    ids = np.zeros(shape, dtype=int)
    ids[1, 1] = 1
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (heights, _empty_min_height_grid(shape), ids, None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))
    monkeypatch.setattr(api, "create_vegetation_height_grid_from_gdf_polygon",
                        lambda *a, **k: np.full(shape, 10.0))


def test_citygml_masks_canopy_under_buildings_by_default(monkeypatch):
    _stub_citygml_with_canopy(monkeypatch)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat")
    assert city.tree_canopy.top[1, 1] == 0.0
    assert city.tree_canopy.top[0, 0] == 10.0
    assert city.tree_canopy.bottom[1, 1] == 0.0


def test_citygml_canopy_mask_can_be_switched_off(monkeypatch):
    _stub_citygml_with_canopy(monkeypatch)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        mask_canopy_under_buildings=False)
    assert city.tree_canopy.top[1, 1] == 10.0


def test_citygml_honours_target_voxel_shape(monkeypatch):
    _stub_citygml_with_canopy(monkeypatch)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        target_voxel_shape=(6, 6, 6), allow_crop_z=True)
    assert city.voxels.classes.shape == (6, 6, 6)
