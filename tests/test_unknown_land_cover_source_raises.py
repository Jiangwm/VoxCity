"""V68 (ADR 0068): unknown land-cover sources raise before the OSM fallback."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

import voxcity.generator.api as api
import voxcity.generator.grids as grids

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def test_unknown_land_cover_source_raises_before_osm_fallback(monkeypatch, tmp_path):
    def raise_ee_unavailable():
        raise RuntimeError("EE unavailable (simulated, no network)")

    monkeypatch.setattr(
        "voxcity.downloader.gee.initialize_earth_engine",
        raise_ee_unavailable,
    )
    with pytest.raises(ValueError, match="Unknown land_cover_source"):
        grids.get_land_cover_grid(
            RECT, 50.0, "NotARealLandCover", str(tmp_path),
            gridvis=False, quiet=True)


def test_known_land_cover_source_still_falls_back_when_ee_unavailable(monkeypatch, tmp_path):
    def raise_ee_unavailable():
        raise RuntimeError("EE unavailable (simulated, no network)")

    osm = gpd.GeoDataFrame(
        {"class": ["Developed space"]},
        geometry=[box(139.770, 35.646, 139.775, 35.650)],
        crs="EPSG:4326",
    )
    monkeypatch.setattr(
        "voxcity.downloader.gee.initialize_earth_engine",
        raise_ee_unavailable,
    )
    monkeypatch.setattr(
        grids, "load_land_cover_gdf_from_osm",
        lambda *a, **k: osm,
    )
    grid = grids.get_land_cover_grid(
        RECT, 50.0, "ESRI 10m Annual Land Cover", str(tmp_path),
        gridvis=False, quiet=True)
    assert grid.shape == (9, 9)
    assert grids.get_last_effective_land_cover_source() == "OpenStreetMap"


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml(monkeypatch):
    shape = (9, 9)
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (None, None, None))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_unknown_land_cover_source_raises(monkeypatch):
    _stub_citygml(monkeypatch)

    def raise_ee_unavailable():
        raise RuntimeError("EE unavailable (simulated, no network)")

    monkeypatch.setattr(
        "voxcity.downloader.gee.initialize_earth_engine",
        raise_ee_unavailable,
    )
    with pytest.raises(ValueError, match="Unknown land_cover_source"):
        api.get_voxcity_CityGML(
            RECT, "NotARealLandCover", "Static", 50.0,
            citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat",
            quiet=True)
