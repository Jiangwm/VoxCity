"""V95 (ADR 0095): parallel canopy repair progress log honors quiet."""
import logging

from voxcity.generator.pipeline import VoxCityPipeline
from voxcity.models import PipelineConfig

from tests.test_parallel_canopy_repair import (
    RECT,
    SHAPE,
    _BuildingStub,
    _DemStub,
    _FallbackCanopyStub,
    _LandCoverStub,
)


_REPAIR = "Repairing canopy grid from land cover after parallel downloads"


def _run(tmp_path, quiet):
    cfg = PipelineConfig(
        rectangle_vertices=RECT,
        meshsize=5.0,
        building_source="OpenStreetMap",
        land_cover_source="OpenStreetMap",
        canopy_height_source="High Resolution 1m Global Canopy Height Maps",
        dem_source="Flat",
        output_dir=str(tmp_path),
        static_tree_height=10.0,
    )
    pipeline = VoxCityPipeline(meshsize=5.0, rectangle_vertices=RECT)
    kwargs = {"quiet": True} if quiet else {}
    return pipeline._run_parallel_downloads(
        cfg,
        _LandCoverStub(),
        _BuildingStub(),
        _FallbackCanopyStub(),
        _DemStub(),
        building_gdf=None,
        terrain_gdf=None,
        kwargs=kwargs,
    )


def test_parallel_canopy_repair_quiet_skips_progress_log(tmp_path, caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        land_cover_grid, _, _, _, _, canopy_top, canopy_bottom, _, _ = _run(
            tmp_path, quiet=True)
    assert canopy_top.shape == land_cover_grid.shape == SHAPE
    assert canopy_bottom.shape == SHAPE
    assert _REPAIR not in caplog.text


def test_parallel_canopy_repair_default_still_logs(tmp_path, caplog):
    with caplog.at_level(logging.INFO, logger="voxcity"):
        _run(tmp_path, quiet=False)
    assert _REPAIR in caplog.text
