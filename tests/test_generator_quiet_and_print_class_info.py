"""V60 (ADR 0060): generator quiet / print_class_info reach voxelization logs."""
import logging

import numpy as np

import voxcity.generator.api as api
from voxcity.generator.voxelizer import Voxelizer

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


def _grids():
    shape = (3, 3)
    bmin = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        bmin[index] = []
    zeros = np.zeros(shape)
    return zeros, bmin, zeros.astype(int), np.ones(shape, dtype=int), zeros, zeros


def test_voxelizer_quiet_skips_info_logs(caplog, propagate_voxcity_logs):
    voxelizer = Voxelizer(voxel_size=1.0, land_cover_source="OpenStreetMap")
    bh, bmin, bid, lc, dem, tree = _grids()
    with caplog.at_level(logging.INFO, logger="voxcity"):
        voxelizer.generate_combined(bh, bmin, bid, lc, dem, tree, quiet=True)
    assert "Generating 3D voxel data" not in caplog.text
    assert "Voxel Grid Semantic Codes" not in caplog.text
    assert "Voxel grid shape" not in caplog.text


def test_citygml_quiet_skips_own_and_voxel_logs(monkeypatch, caplog, propagate_voxcity_logs):
    _stub_citygml_run(monkeypatch)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat",
            quiet=True)
    assert "Creating building height grid" not in caplog.text
    assert "Generating 3D voxel data" not in caplog.text
    assert "Voxel Grid Semantic Codes" not in caplog.text


def test_pipeline_forwards_print_class_info_false(monkeypatch, caplog, propagate_voxcity_logs):
    from voxcity.generator.pipeline import VoxCityPipeline, PipelineConfig

    shape = (4, 4)
    bmin = _empty_min_height_grid(shape)

    class Land:
        def build_grid(self, *a, **k):
            return np.full(shape, 10, dtype=int)

    class Build:
        def build_grids(self, *a, **k):
            return np.zeros(shape), bmin, np.zeros(shape, dtype=int), None

    class Canopy:
        tree_gdf = None

        def build_grids(self, *a, **k):
            return np.zeros(shape), np.zeros(shape)

    class Dem:
        def build_grid(self, *a, **k):
            return np.zeros(shape)

    monkeypatch.setattr(
        "voxcity.generator.pipeline.LandCoverSourceFactory.create", lambda *a, **k: Land())
    monkeypatch.setattr(
        "voxcity.generator.pipeline.BuildingSourceFactory.create", lambda *a, **k: Build())
    monkeypatch.setattr(
        "voxcity.generator.pipeline.CanopySourceFactory.create", lambda *a, **k: Canopy())
    monkeypatch.setattr(
        "voxcity.generator.pipeline.DemSourceFactory.create", lambda *a, **k: Dem())

    cfg = PipelineConfig(
        rectangle_vertices=RECT, meshsize=5.0,
        land_cover_source="OpenStreetMap", building_source="OpenStreetMap",
        dem_source="Flat", canopy_height_source="Static",
        output_dir="output", gridvis=False, parallel_download=False,
    )
    with caplog.at_level(logging.INFO, logger="voxcity"):
        VoxCityPipeline(meshsize=5.0, rectangle_vertices=RECT).run(
            cfg, print_class_info=False)
    assert "Generating 3D voxel data" in caplog.text
    assert "Voxel Grid Semantic Codes" not in caplog.text
