"""V92 (ADR 0092): footprints without a height column rasterize as missing height."""
import geopandas as gpd
from shapely.geometry import Polygon

import voxcity.generator.grids as grids
from voxcity.geoprocessor.raster.buildings import (
    create_building_height_grid_from_gdf_polygon,
)


RECT = [(0.0, 0.0), (0.0, 0.001), (0.001, 0.001), (0.001, 0.0)]
_POLY = Polygon([
    (0.0002, 0.0002), (0.0004, 0.0002),
    (0.0004, 0.0004), (0.0002, 0.0004),
])


def _footprints_without_height():
    return gpd.GeoDataFrame(
        {"geometry": [_POLY]}, geometry="geometry", crs="EPSG:4326")


def _write_gpkg_without_height(path):
    _footprints_without_height().to_file(path, driver="GPKG")


def test_rasterizer_missing_height_column_is_zero():
    height, _, _, filtered = create_building_height_grid_from_gdf_polygon(
        _footprints_without_height(), 50.0, RECT, quiet=True)
    assert float(height.max()) == 0.0
    assert "height" in filtered.columns
    assert float(filtered.iloc[0]["height"]) == 0.0


def test_rasterizer_missing_height_column_uses_complement_height():
    height, _, _, _ = create_building_height_grid_from_gdf_polygon(
        _footprints_without_height(), 50.0, RECT,
        complement_height=10.0, quiet=True)
    assert float(height.max()) == 10.0


def test_local_file_without_height_column_builds_grid(tmp_path):
    path = tmp_path / "buildings.gpkg"
    _write_gpkg_without_height(path)
    height, _, _, filtered = grids.get_building_height_grid(
        RECT, 50.0, "Local file", str(tmp_path / "out"),
        building_path=str(path), gridvis=False, quiet=True)
    assert float(height.max()) == 0.0
    assert len(filtered) == 1


def test_geodataframe_without_height_column_builds_grid(tmp_path):
    height, _, _, filtered = grids.get_building_height_grid(
        RECT, 50.0, "GeoDataFrame", str(tmp_path),
        building_gdf=_footprints_without_height(),
        gridvis=False, quiet=True)
    assert float(height.max()) == 0.0
    assert len(filtered) == 1


def test_local_file_without_height_honors_complement_height(tmp_path):
    path = tmp_path / "buildings.gpkg"
    _write_gpkg_without_height(path)
    height, _, _, _ = grids.get_building_height_grid(
        RECT, 50.0, "Local file", str(tmp_path / "out"),
        building_path=str(path), building_complement_height=10,
        gridvis=False, quiet=True)
    assert float(height.max()) == 10.0
