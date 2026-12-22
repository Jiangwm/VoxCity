"""V101 (ADR 0101): complementary GeoTIFF heights fill MultiPolygon footprints."""
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import MultiPolygon, box

from voxcity.geoprocessor.heights import extract_building_heights_from_geotiff
from voxcity.geoprocessor.raster.buildings import (
    create_building_height_grid_from_gdf_polygon,
)


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
PART1 = box(139.7710, 35.6470, 139.7718, 35.6478)
PART2 = box(139.7720, 35.6470, 139.7728, 35.6478)


def _write_height_raster(path, value=20.0):
    west, north = 139.770, 35.650
    res = 0.0002
    size = 30
    data = np.full((size, size), value, dtype=np.float32)
    transform = from_origin(west, north, res, res)
    with rasterio.open(
        path, "w", driver="GTiff", height=size, width=size, count=1,
        dtype="float32", crs="EPSG:4326", transform=transform, nodata=-9999,
    ) as dst:
        dst.write(data, 1)


def test_geotiff_fills_multipolygon_missing_height(tmp_path):
    path = tmp_path / "comp.tif"
    _write_height_raster(path)
    gdf = gpd.GeoDataFrame({
        "id": [1],
        "height": [0.0],
        "geometry": [MultiPolygon([PART1, PART2])],
    }, crs="EPSG:4326")
    result = extract_building_heights_from_geotiff(str(path), gdf, quiet=True)
    assert float(result.iloc[0]["height"]) == 20.0


def test_geotiff_still_fills_polygon_missing_height(tmp_path):
    path = tmp_path / "comp.tif"
    _write_height_raster(path)
    gdf = gpd.GeoDataFrame({
        "id": [1],
        "height": [0.0],
        "geometry": [PART1],
    }, crs="EPSG:4326")
    result = extract_building_heights_from_geotiff(str(path), gdf, quiet=True)
    assert float(result.iloc[0]["height"]) == 20.0


def test_rasterizer_uses_multipolygon_complement_height(tmp_path):
    path = tmp_path / "comp.tif"
    _write_height_raster(path)
    gdf = gpd.GeoDataFrame({
        "id": [1],
        "height": [0.0],
        "geometry": [MultiPolygon([PART1, PART2])],
    }, crs="EPSG:4326")
    heights, *_ = create_building_height_grid_from_gdf_polygon(
        gdf, 50.0, RECT, geotiff_path_comp=str(path), quiet=True)
    assert float(np.nanmax(heights)) == 20.0
