"""V69 (ADR 0069): complementary raster ValueError is not swallowed."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

import voxcity.generator.grids as grids

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _gdf():
    return gpd.GeoDataFrame(
        {"height": [10.0], "id": [1]},
        geometry=[box(139.771, 35.647, 139.773, 35.649)],
        crs="EPSG:4326",
    )


def _stub_ee_download(monkeypatch, tmp_path, saver_name):
    monkeypatch.setattr(
        "voxcity.downloader.gee.initialize_earth_engine",
        lambda *a, **k: None,
    )
    monkeypatch.setattr(
        "voxcity.downloader.gee.get_roi",
        lambda *a, **k: object(),
    )

    def fake_save(*args, **kwargs):
        with open(args[1], "wb") as handle:
            handle.write(b"tif")

    monkeypatch.setattr(f"voxcity.downloader.gee.{saver_name}", fake_save)


def test_open_building_complement_valueerror_propagates(monkeypatch, tmp_path):
    _stub_ee_download(monkeypatch, tmp_path, "save_geotiff_open_buildings_temporal")

    def boom(*args, **kwargs):
        if kwargs.get("geotiff_path_comp"):
            raise ValueError("rasterizer rejected complementary geotiff")
        raise AssertionError("base rasterizer should not run after complement failure")

    monkeypatch.setattr(grids, "create_building_height_grid_from_gdf_polygon", boom)
    with pytest.raises(ValueError, match="rasterizer rejected complementary geotiff"):
        grids.get_building_height_grid(
            RECT, 50.0, "GeoDataFrame", str(tmp_path),
            building_gdf=_gdf(),
            building_complementary_source="Open Building 2.5D Temporal",
            gridvis=False, quiet=True)


def test_dsm_dtm_complement_valueerror_propagates(monkeypatch, tmp_path):
    _stub_ee_download(monkeypatch, tmp_path, "save_geotiff_dsm_minus_dtm")

    def boom(*args, **kwargs):
        if kwargs.get("geotiff_path_comp"):
            raise ValueError("rasterizer rejected complementary geotiff")
        raise AssertionError("base rasterizer should not run after complement failure")

    monkeypatch.setattr(grids, "create_building_height_grid_from_gdf_polygon", boom)
    with pytest.raises(ValueError, match="rasterizer rejected complementary geotiff"):
        grids.get_building_height_grid(
            RECT, 50.0, "GeoDataFrame", str(tmp_path),
            building_gdf=_gdf(),
            building_complementary_source="England 1m DSM - DTM",
            gridvis=False, quiet=True)


def test_open_building_complement_ee_failure_still_falls_back(monkeypatch, tmp_path):
    def raise_ee(*args, **kwargs):
        raise RuntimeError("EE unavailable (simulated)")

    monkeypatch.setattr("voxcity.downloader.gee.get_roi", raise_ee)
    heights, _min_h, _ids, _filtered = grids.get_building_height_grid(
        RECT, 50.0, "GeoDataFrame", str(tmp_path),
        building_gdf=_gdf(),
        building_complementary_source="Open Building 2.5D Temporal",
        gridvis=False, quiet=True)
    assert heights.shape == (9, 9)
    assert float(np.max(heights)) == pytest.approx(10.0)
