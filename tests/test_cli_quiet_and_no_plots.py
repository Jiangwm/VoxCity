"""V59 (ADR 0059): CLI generate does not plot; -q suppresses progress prints."""
import geopandas as gpd
import numpy as np

from voxcity.generator.pipeline import OSMCanopyStrategy, VoxCityPipeline
from voxcity.models import PipelineConfig


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def test_osm_canopy_quiet_skips_progress_prints(monkeypatch, capsys):
    empty = gpd.GeoDataFrame({"geometry": []}, geometry="geometry", crs="EPSG:4326")
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: empty,
    )
    cfg = PipelineConfig(
        rectangle_vertices=RECT, meshsize=50.0,
        building_source="OpenStreetMap", land_cover_source="OpenStreetMap",
        canopy_height_source="OpenStreetMap", dem_source="Flat",
        output_dir=".",
    )
    OSMCanopyStrategy(cfg).build_grids(RECT, 50.0, np.zeros((4, 4)), ".", quiet=True)
    assert "Downloading tree data" not in capsys.readouterr().out


def test_osm_canopy_default_still_prints(monkeypatch, capsys):
    empty = gpd.GeoDataFrame({"geometry": []}, geometry="geometry", crs="EPSG:4326")
    monkeypatch.setattr(
        "voxcity.downloader.osm.load_tree_gdf_from_osm",
        lambda *a, **k: empty,
    )
    cfg = PipelineConfig(
        rectangle_vertices=RECT, meshsize=50.0,
        building_source="OpenStreetMap", land_cover_source="OpenStreetMap",
        canopy_height_source="OpenStreetMap", dem_source="Flat",
        output_dir=".",
    )
    OSMCanopyStrategy(cfg).build_grids(RECT, 50.0, np.zeros((4, 4)), ".")
    assert "Downloading tree data from OpenStreetMap..." in capsys.readouterr().out


class _StubLand:
    def build_grid(self, *a, **k):
        return np.zeros((2, 2), dtype=int)


class _StubBuild:
    def build_grids(self, *a, **k):
        z = np.zeros((2, 2))
        return z, np.zeros((2, 2), dtype=object), z.astype(int), None


class _StubCanopy:
    def build_grids(self, *a, **k):
        z = np.zeros((2, 2))
        return z, z


class _StubDem:
    def build_grid(self, *a, **k):
        return np.zeros((2, 2))


def test_parallel_download_quiet_skips_banner(capsys):
    cfg = PipelineConfig(
        rectangle_vertices=RECT, meshsize=50.0,
        building_source="OpenStreetMap", land_cover_source="OpenStreetMap",
        canopy_height_source="Static", dem_source="Flat",
        output_dir=".",
    )
    VoxCityPipeline(meshsize=50.0, rectangle_vertices=RECT)._run_parallel_downloads(
        cfg, _StubLand(), _StubBuild(), _StubCanopy(), _StubDem(),
        None, None, {"quiet": True},
    )
    assert "Downloading data in parallel mode" not in capsys.readouterr().out
