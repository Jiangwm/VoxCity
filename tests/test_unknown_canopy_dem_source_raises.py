"""V62 (ADR 0062): unknown canopy and DEM sources raise ValueError."""
import numpy as np
import pytest

import voxcity.generator.api as api
import voxcity.generator.grids as grids
from voxcity.generator.pipeline import SourceDemStrategy

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def test_unknown_canopy_source_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="Unknown canopy_height_source"):
        grids.get_canopy_height_grid(
            RECT, 50.0, "NotARealCanopy", str(tmp_path),
            gridvis=False, quiet=True)


def test_static_canopy_still_returns_zeros_without_land_cover(tmp_path):
    top, bottom = grids.get_canopy_height_grid(
        RECT, 50.0, "Static", str(tmp_path), gridvis=False, quiet=True)
    assert top.shape == (9, 9)
    assert float(np.max(top)) == 0.0
    assert bottom.shape == top.shape


def test_known_canopy_source_still_falls_back_when_ee_unavailable(tmp_path, monkeypatch):
    def raise_ee_unavailable():
        raise RuntimeError("EE unavailable (simulated, no network)")

    monkeypatch.setattr(
        "voxcity.downloader.gee.initialize_earth_engine",
        raise_ee_unavailable,
    )
    top, bottom = grids.get_canopy_height_grid(
        RECT, 50.0, "ETH Global Sentinel-2 10m Canopy Height (2020)",
        str(tmp_path), gridvis=False, quiet=True)
    assert top.shape == (9, 9)
    assert float(np.max(top)) == 0.0
    assert bottom.shape == top.shape


def test_unknown_dem_source_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="Unknown dem_source"):
        grids.get_dem_grid(
            RECT, 50.0, "NotARealDEM", str(tmp_path),
            gridvis=False, quiet=True)


def test_known_dem_source_still_falls_back_when_ee_unavailable(tmp_path, monkeypatch):
    def raise_ee_unavailable():
        raise RuntimeError("EE unavailable (simulated, no network)")

    monkeypatch.setattr(
        "voxcity.downloader.gee.initialize_earth_engine",
        raise_ee_unavailable,
    )
    grid = grids.get_dem_grid(
        RECT, 50.0, "USGS 3DEP 1m", str(tmp_path),
        gridvis=False, quiet=True)
    assert grid.shape == (9, 9)
    assert float(np.max(grid)) == 0.0


def test_flat_dem_source_returns_zeros(tmp_path):
    grid = grids.get_dem_grid(
        RECT, 50.0, "Flat", str(tmp_path), gridvis=False, quiet=True)
    assert grid.shape == (9, 9)
    assert float(np.max(grid)) == 0.0


def test_local_file_dem_missing_path_raises(tmp_path):
    with pytest.raises(ValueError, match="needs dem_path"):
        grids.get_dem_grid(
            RECT, 50.0, "Local file", str(tmp_path),
            gridvis=False, quiet=True)


def test_pipeline_unknown_dem_source_propagates(tmp_path):
    strat = SourceDemStrategy("NotARealDEM")
    with pytest.raises(ValueError, match="Unknown dem_source"):
        strat.build_grid(RECT, 50.0, None, str(tmp_path), quiet=True, gridvis=False)


def test_pipeline_dem_download_error_still_falls_back(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("API error")

    monkeypatch.setattr("voxcity.generator.pipeline.get_dem_grid", boom)
    strat = SourceDemStrategy("USGS 3DEP 1m")
    lc = np.ones((4, 4), dtype=float)
    result = strat.build_grid(RECT, 50.0, lc, "output")
    assert result.shape == (4, 4)
    assert np.all(result == 0)


def _stub_citygml_run(monkeypatch):
    import geopandas as gpd
    from shapely.geometry import box

    shape = (4, 4)
    gdf = gpd.GeoDataFrame(
        {"height": [10.0], "id": [1]},
        geometry=[box(139.771, 35.647, 139.773, 35.649)],
        crs="EPSG:4326",
    )
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (gdf, None, None))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    heights = np.zeros(shape)
    heights[1, 1] = 20.0
    bmin = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        bmin[index] = []
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (heights, bmin, np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_unknown_canopy_source_raises(monkeypatch):
    _stub_citygml_run(monkeypatch)
    with pytest.raises(ValueError, match="Unknown canopy_height_source"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "NotARealCanopy", 5.0,
            citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat")


def test_citygml_unknown_dem_source_raises(monkeypatch):
    _stub_citygml_run(monkeypatch)
    with pytest.raises(ValueError, match="Unknown dem_source"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0,
            citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="NotARealDEM")
