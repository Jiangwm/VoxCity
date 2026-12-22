"""V49 (ADR 0049): CityGML path honours voxelizer kwargs used by get_voxcity."""
import numpy as np
import pytest

import voxcity.generator.api as api

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml_run(monkeypatch):
    shape = (4, 4)
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (None, None, None))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    heights = np.zeros(shape)
    heights[1, 1] = 20.0
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (heights, _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_honours_max_voxel_ram_mb(monkeypatch):
    _stub_citygml_run(monkeypatch)
    with pytest.raises(MemoryError, match="exceeds limit"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat",
            max_voxel_ram_mb=1e-8)


def test_citygml_honours_voxel_dtype(monkeypatch):
    _stub_citygml_run(monkeypatch)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        voxel_dtype=np.int16)
    assert city.voxels.classes.dtype == np.int16


def test_citygml_default_voxel_dtype_stays_int8(monkeypatch):
    _stub_citygml_run(monkeypatch)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat")
    assert city.voxels.classes.dtype == np.int8


def test_citygml_print_class_info_false_skips_voxel_legend(monkeypatch, caplog, propagate_voxcity_logs):
    import logging
    _stub_citygml_run(monkeypatch)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat",
            print_class_info=False)
    assert "Voxel Grid Semantic Codes" not in caplog.text
