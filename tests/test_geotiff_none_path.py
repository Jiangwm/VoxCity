"""V137 (ADR 0137): complementary GeoTIFF extraction requires a path."""
import numpy as np
import geopandas as gpd
import pytest
import rasterio
from rasterio.errors import RasterioIOError
from rasterio.transform import from_origin
from shapely.geometry import box

from voxcity.geoprocessor.heights import extract_building_heights_from_geotiff


POLY = box(139.7710, 35.6470, 139.7718, 35.6478)


def _gdf():
    return gpd.GeoDataFrame(
        {"id": [1], "height": [0.0], "geometry": [POLY]},
        crs="EPSG:4326",
    )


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


def test_none_path_raises_value_error():
    with pytest.raises(ValueError, match="GeoTIFF path"):
        extract_building_heights_from_geotiff(None, _gdf(), quiet=True)


def test_missing_file_still_raises_io_error():
    with pytest.raises(RasterioIOError):
        extract_building_heights_from_geotiff(
            "/tmp/does-not-exist-v137.tif", _gdf(), quiet=True
        )


def test_valid_geotiff_still_fills_missing_height(tmp_path):
    path = tmp_path / "comp.tif"
    _write_height_raster(path)
    result = extract_building_heights_from_geotiff(str(path), _gdf(), quiet=True)
    assert float(result.iloc[0]["height"]) == 20.0


def test_missing_geometry_still_raises_before_path_check():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [0.0]})
    with pytest.raises(ValueError, match="geometry"):
        extract_building_heights_from_geotiff(None, gdf, quiet=True)
