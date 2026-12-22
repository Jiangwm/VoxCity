"""V55 (ADR 0055): mapvis draws the generation grids on a basemap."""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np

import voxcity.generator.api as api
from voxcity.generator.pipeline import VoxCityPipeline

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _pipeline_cfg(**overrides):
    defaults = dict(
        meshsize=5.0,
        rectangle_vertices=RECT,
        land_cover_source="OpenStreetMap",
        building_source="OpenStreetMap",
        canopy_height_source="Static",
        dem_source="Flat",
        output_dir="output",
        gridvis=False,
        mapvis=False,
        parallel_download=False,
        remove_perimeter_object=None,
        trunk_height_ratio=0.5,
        land_cover_options={},
        building_options={},
        canopy_options={},
        dem_options={},
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def _stub_strategies(shape=(4, 4)):
    lc = MagicMock()
    lc.build_grid.return_value = np.full(shape, 10, dtype=np.int8)
    buildings = MagicMock()
    buildings.build_grids.return_value = (
        np.zeros(shape), _empty_min_height_grid(shape),
        np.zeros(shape, dtype=int), None,
    )
    canopy = MagicMock()
    canopy.build_grids.return_value = (np.zeros(shape), np.zeros(shape))
    canopy.tree_gdf = None
    dem = MagicMock()
    dem.build_grid.return_value = np.zeros(shape)
    voxelizer = MagicMock()
    voxelizer.generate_combined.return_value = np.zeros(shape + (2,), dtype=np.int8)
    return lc, buildings, canopy, dem, voxelizer


def _run_pipeline(cfg):
    lc, buildings, canopy, dem, voxelizer = _stub_strategies()
    with patch("voxcity.generator.pipeline.LandCoverSourceFactory") as lc_f, \
            patch("voxcity.generator.pipeline.BuildingSourceFactory") as b_f, \
            patch("voxcity.generator.pipeline.CanopySourceFactory") as c_f, \
            patch("voxcity.generator.pipeline.DemSourceFactory") as d_f, \
            patch("voxcity.generator.pipeline.Voxelizer", return_value=voxelizer), \
            patch("voxcity.visualizer.grids.visualize_landcover_grid_on_basemap") as lc_map, \
            patch("voxcity.visualizer.grids.visualize_numerical_grid_on_basemap") as num_map, \
            patch("voxcity.generator.grids.get_last_effective_land_cover_source",
                  return_value=None):
        lc_f.create.return_value = lc
        b_f.create.return_value = buildings
        c_f.create.return_value = canopy
        d_f.create.return_value = dem
        VoxCityPipeline(meshsize=cfg.meshsize, rectangle_vertices=cfg.rectangle_vertices).run(cfg)
        return lc_map, num_map


def test_pipeline_mapvis_draws_four_grids():
    lc_map, num_map = _run_pipeline(_pipeline_cfg(mapvis=True))
    assert lc_map.call_count == 1
    assert num_map.call_count == 3
    assert lc_map.call_args.kwargs["source"] == "OpenStreetMap"


def test_pipeline_mapvis_default_draws_nothing():
    lc_map, num_map = _run_pipeline(_pipeline_cfg())
    assert lc_map.call_count == 0
    assert num_map.call_count == 0


def _stub_citygml(monkeypatch):
    shape = (4, 4)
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


def test_citygml_mapvis_draws_four_grids(monkeypatch):
    _stub_citygml(monkeypatch)
    calls = {"lc": 0, "num": 0}

    def fake_lc(*args, **kwargs):
        calls["lc"] += 1

    def fake_num(*args, **kwargs):
        calls["num"] += 1

    monkeypatch.setattr(
        "voxcity.visualizer.grids.visualize_landcover_grid_on_basemap", fake_lc)
    monkeypatch.setattr(
        "voxcity.visualizer.grids.visualize_numerical_grid_on_basemap", fake_num)

    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, mapvis=True, save_voxcity_data=False, dem_source="Flat")
    assert calls == {"lc": 1, "num": 3}


def test_citygml_mapvis_default_draws_nothing(monkeypatch):
    _stub_citygml(monkeypatch)
    calls = {"n": 0}

    def fake(*args, **kwargs):
        calls["n"] += 1

    monkeypatch.setattr(
        "voxcity.visualizer.grids.visualize_landcover_grid_on_basemap", fake)
    monkeypatch.setattr(
        "voxcity.visualizer.grids.visualize_numerical_grid_on_basemap", fake)

    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat")
    assert calls["n"] == 0
