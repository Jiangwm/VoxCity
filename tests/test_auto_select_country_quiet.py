"""V94 (ADR 0094): auto-select country detection log honors quiet."""
import logging

import geopandas as gpd
import numpy as np

import voxcity.generator.api as api
import voxcity.generator.pipeline as pipeline
from voxcity.geoprocessor.raster.core import compute_grid_shape


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
_DETECTED = "Detected country for ROI center"


def test_auto_select_quiet_skips_country_log(monkeypatch, caplog):
    monkeypatch.setattr(
        "voxcity.geoprocessor.utils.get_country_name", lambda *a, **k: "Japan")
    with caplog.at_level(logging.INFO, logger="voxcity"):
        sources = api.auto_select_data_sources(RECT, quiet=True)
    assert sources["land_cover_source"] == "OpenEarthMapJapan"
    assert _DETECTED not in caplog.text


def test_auto_select_default_still_logs_country(monkeypatch, caplog):
    monkeypatch.setattr(
        "voxcity.geoprocessor.utils.get_country_name", lambda *a, **k: "Japan")
    with caplog.at_level(logging.INFO, logger="voxcity"):
        api.auto_select_data_sources(RECT)
    assert _DETECTED in caplog.text


def test_get_voxcity_quiet_auto_select_skips_country_log(monkeypatch, caplog):
    shape = compute_grid_shape(RECT, 50.0)
    zeros = np.zeros(shape, dtype=float)
    empty_buildings = gpd.GeoDataFrame(
        {"height": [], "geometry": []}, geometry="geometry", crs="EPSG:4326")
    monkeypatch.setattr(
        "voxcity.geoprocessor.utils.get_country_name", lambda *a, **k: "Japan")
    monkeypatch.setattr(
        pipeline, "get_land_cover_grid",
        lambda *a, **k: np.zeros(shape, dtype=int))
    monkeypatch.setattr(
        pipeline, "get_canopy_height_grid",
        lambda *a, **k: (zeros, zeros))
    monkeypatch.setattr(
        pipeline, "get_dem_grid",
        lambda *a, **k: zeros)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        api.get_voxcity(
            RECT, 50.0,
            building_source="GeoDataFrame",
            building_gdf=empty_buildings,
            building_complementary_source="None",
            land_cover_source="OpenStreetMap",
            dem_source="Flat",
            save_voxcity_data=False,
            quiet=True,
            gridvis=False,
            print_class_info=False,
            detect_ocean=False,
            parallel_download=False,
        )
    assert _DETECTED not in caplog.text
    assert "Auto-selecting data sources" not in caplog.text
