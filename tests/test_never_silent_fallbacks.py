"""Fallbacks that used to swallow failures silently now log a warning (ADR 0020).

The voxcity logger does not propagate to root, so a handler is attached to it.
"""
import logging

import geopandas as gpd
import numpy as np
import pytest
import rasterio.features
from shapely.geometry import box

from tests.conftest import make_city
from voxcity.geoprocessor.raster.landcover import create_land_cover_grid_from_gdf_polygon
from voxcity.simulator.visibility import view as view_mod


class _Records(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


@pytest.fixture
def vlog():
    h = _Records()
    lg = logging.getLogger("voxcity")
    old = lg.level
    lg.addHandler(h)
    lg.setLevel(logging.DEBUG)
    yield h.records
    lg.removeHandler(h)
    lg.setLevel(old)


_RECT = [(139.700, 35.680), (139.702, 35.680), (139.702, 35.6818), (139.700, 35.6818)]


def _lc_gdf():
    return gpd.GeoDataFrame(
        {"class": ["Tree", "Tree", "Water"]},
        geometry=[box(139.7002, 35.6802, 139.7008, 35.6808),
                  box(139.7012, 35.6810, 139.7018, 35.6816),
                  box(139.7010, 35.6801, 139.7016, 35.6806)],
        crs="EPSG:4326")


def test_landcover_batch_failure_warns_and_counts_dropped(monkeypatch, vlog):
    gdf = _lc_gdf()
    ref = create_land_cover_grid_from_gdf_polygon(gdf, 10.0, "OpenStreetMap", _RECT, detect_ocean=False)
    real = rasterio.features.rasterize
    bad = gdf.geometry.iloc[1]

    def flaky(shapes, *a, **k):
        shapes = list(shapes)
        if len(shapes) > 1 or shapes[0][0].equals(bad):
            raise ValueError("synthetic rasterize failure")
        return real(shapes, *a, **k)

    monkeypatch.setattr(rasterio.features, "rasterize", flaky)
    got = create_land_cover_grid_from_gdf_polygon(gdf, 10.0, "OpenStreetMap", _RECT, detect_ocean=False)
    msgs = [r.getMessage() for r in vlog if r.levelno >= logging.WARNING]
    assert any("Batch rasterization failed for land-cover class 'Tree'" in m for m in msgs)
    assert any("Dropped 1 of 2 'Tree' geometries" in m for m in msgs)
    # The surviving tree polygon and the water polygon are still rasterized;
    # only cells of the dropped polygon differ from the reference.
    assert (got == "Water").sum() == (ref == "Water").sum()
    assert 0 < (got == "Tree").sum() < (ref == "Tree").sum()


def test_landcover_success_path_logs_no_warning(vlog):
    create_land_cover_grid_from_gdf_polygon(_lc_gdf(), 10.0, "OpenStreetMap", _RECT, detect_ocean=False)
    assert not [r for r in vlog if r.levelno >= logging.WARNING]


def _city():
    city = make_city(shape=(10, 9, 8), meshsize=2.0)
    v = np.zeros((10, 9, 8), dtype=np.int8)
    v[:, :, 0] = 1
    v[3:6, 3:6, 1:6] = -3
    city.voxels.classes = v
    return city


def test_surface_view_factor_fast_path_failure_is_logged(monkeypatch, vlog):
    city = _city()
    ref = view_mod.get_surface_view_factor(city, N_azimuth=6, N_elevation=2, fast_path=False)

    def boom(*a, **k):
        raise RuntimeError("synthetic kernel failure")

    monkeypatch.setattr(view_mod, "_compute_view_factor_faces_progress", boom)
    got = view_mod.get_surface_view_factor(city, N_azimuth=6, N_elevation=2)
    assert any("Surface view-factor fast path failed" in r.getMessage() for r in vlog
               if r.levelno == logging.WARNING)
    np.testing.assert_array_equal(got.metadata["view_factor_values"],
                                  ref.metadata["view_factor_values"])


def test_process_grid_fallback_is_logged_and_matches(monkeypatch, vlog):
    from voxcity.geoprocessor.raster import core
    bi = np.array([[0, 2, 2], [5, 5, 0]], dtype=np.int64)
    dem = np.array([[1.0, 2.0, 4.0], [3.0, 7.0, 0.5]])
    ref = core.process_grid(bi, dem)

    def boom(*a, **k):
        raise MemoryError("synthetic")

    monkeypatch.setattr(core, "process_grid_optimized", boom)
    got = core.process_grid(bi, dem)
    np.testing.assert_allclose(got, ref)
    assert any("Optimized process_grid failed" in r.getMessage() for r in vlog
               if r.levelno == logging.WARNING)
