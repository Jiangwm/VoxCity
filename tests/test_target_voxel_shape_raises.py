"""V53 (ADR 0053): invalid target_voxel_shape must not be swallowed."""
import warnings

import numpy as np
import pytest

import voxcity.generator.api as api
from tests.conftest import make_city

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


class _StubPipeline:
    def __init__(self, *args, **kwargs):
        pass

    def run(self, cfg, **kwargs):
        return make_city(shape=(4, 5, 6))


def _get_voxcity(**kwargs):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return api.get_voxcity(
            RECT, 5.0,
            building_source="OpenStreetMap",
            land_cover_source="OpenStreetMap",
            canopy_height_source="Static",
            dem_source="Flat",
            building_complementary_source="None",
            save_voxcity_data=False,
            gridvis=False,
            **kwargs,
        )


def test_get_voxcity_invalid_target_shape_raises(monkeypatch):
    monkeypatch.setattr(api, "VoxCityPipeline", _StubPipeline)
    with pytest.raises((TypeError, ValueError)):
        _get_voxcity(target_voxel_shape="bad")


def test_get_voxcity_valid_target_shape_still_applies(monkeypatch):
    monkeypatch.setattr(api, "VoxCityPipeline", _StubPipeline)
    city = _get_voxcity(target_voxel_shape=(6, 7, 8), allow_crop_z=True)
    assert city.voxels.classes.shape == (6, 7, 8)


def _stub_citygml(monkeypatch):
    shape = (4, 4)
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (None, None, None))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    minh = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        minh[index] = []
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), minh, np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_invalid_target_shape_raises(monkeypatch):
    _stub_citygml(monkeypatch)
    with pytest.raises((TypeError, ValueError)):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat",
            target_voxel_shape="bad")
