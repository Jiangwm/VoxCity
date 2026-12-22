"""V84 (ADR 0084): ocean-detection progress logs honor quiet."""
import logging

import geopandas as gpd
from shapely.geometry import Polygon, box

import voxcity.downloader.ocean as ocean
import voxcity.generator.grids as grids
from voxcity.geoprocessor.raster.landcover import (
    create_land_cover_grid_from_gdf_polygon,
)


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]

_PARK = gpd.GeoDataFrame(
    {"class": ["Park"], "geometry": [Polygon([
        (139.770, 35.646), (139.771, 35.646),
        (139.771, 35.647), (139.770, 35.647),
    ])]},
    geometry="geometry",
    crs="EPSG:4326",
)

# Land covers only the western half, so default cells on the east become Water.
_LAND = box(139.770, 35.646, 139.7725, 35.650)


def test_rasterizer_quiet_skips_ocean_log(monkeypatch, caplog):
    monkeypatch.setattr(ocean, "get_land_polygon_for_area", lambda *a, **k: _LAND)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        grid = create_land_cover_grid_from_gdf_polygon(
            _PARK, 50.0, "OpenStreetMap", RECT, detect_ocean=True, quiet=True)
    assert (grid == "Water").any()
    assert "Ocean detection:" not in caplog.text


def test_rasterizer_default_still_logs_ocean(monkeypatch, caplog):
    monkeypatch.setattr(ocean, "get_land_polygon_for_area", lambda *a, **k: _LAND)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        grid = create_land_cover_grid_from_gdf_polygon(
            _PARK, 50.0, "OpenStreetMap", RECT, detect_ocean=True)
    assert (grid == "Water").any()
    assert "Ocean detection:" in caplog.text


def test_land_cover_grid_quiet_skips_ocean_log(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(
        grids, "load_land_cover_gdf_from_osm", lambda *a, **k: _PARK)
    monkeypatch.setattr(ocean, "get_land_polygon_for_area", lambda *a, **k: _LAND)
    with caplog.at_level(logging.INFO, logger="voxcity"):
        grid = grids.get_land_cover_grid(
            RECT, 50.0, "OpenStreetMap", str(tmp_path),
            gridvis=False, quiet=True, print_class_info=False,
            detect_ocean=True, use_download_cache=False)
    assert grid.size > 0
    assert "Ocean detection:" not in caplog.text
    assert "Creating Land Use Land Cover grid" not in caplog.text
