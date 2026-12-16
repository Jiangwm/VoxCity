"""Differential tests: batched point-crown rasterization vs the legacy loop (ADR 0012).

_legacy_point_crowns is the per-tree loop from create_canopy_grids_from_tree_gdf
before V11, copied verbatim apart from being lifted into a function. The batched
_rasterize_point_crowns must produce bit-identical grids.
"""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point, box

from voxcity.geoprocessor.raster import canopy as canopy_mod
from voxcity.geoprocessor.raster.canopy import (
    _rasterize_point_crowns,
    create_canopy_grids_from_tree_gdf,
)


def _legacy_point_crowns(canopy_top, canopy_bottom, alpha_m_all, beta_m_all, top_heights,
                         bot_heights, diameters, adjusted_meshsize, i_centers_m, j_centers_m):
    nx, ny = canopy_top.shape
    for idx in range(len(top_heights)):
        top_h = top_heights[idx]
        bot_h = bot_heights[idx]
        dia = diameters[idx]
        alpha_m = alpha_m_all[idx]
        beta_m = beta_m_all[idx]
        R = dia / 2.0
        a = max((top_h - bot_h) / 2.0, 0.0)
        z0 = (top_h + bot_h) / 2.0
        du_cells = int(R / adjusted_meshsize[0] + 2)
        dv_cells = int(R / adjusted_meshsize[1] + 2)
        i_center_idx = int(alpha_m / adjusted_meshsize[0])
        j_center_idx = int(beta_m / adjusted_meshsize[1])
        i_min = max(0, i_center_idx - du_cells)
        i_max = min(nx - 1, i_center_idx + du_cells)
        j_min = max(0, j_center_idx - dv_cells)
        j_max = min(ny - 1, j_center_idx + dv_cells)
        if i_min > i_max or j_min > j_max:
            continue
        ic = i_centers_m[i_min:i_max + 1][:, None]
        jc = j_centers_m[j_min:j_max + 1][None, :]
        di = ic - alpha_m
        dj = jc - beta_m
        r = np.sqrt(di * di + dj * dj)
        within = r <= R
        if not np.any(within):
            continue
        ratio = np.clip(r / max(R, 1e-9), 0.0, 1.0)
        factor = np.sqrt(1.0 - ratio * ratio)
        local_top = z0 + a * factor
        local_bot = z0 - a * factor
        local_top_masked = np.where(within, local_top, 0.0)
        local_bot_masked = np.where(within, local_bot, 0.0)
        canopy_top[i_min:i_max + 1, j_min:j_max + 1] = np.maximum(
            canopy_top[i_min:i_max + 1, j_min:j_max + 1], local_top_masked)
        canopy_bottom[i_min:i_max + 1, j_min:j_max + 1] = np.maximum(
            canopy_bottom[i_min:i_max + 1, j_min:j_max + 1], local_bot_masked)


def _random_case(seed, nx=37, ny=29, n=400):
    rng = np.random.default_rng(seed)
    mesh = (rng.uniform(0.7, 3.0), rng.uniform(0.7, 3.0))
    ext = (nx * mesh[0], ny * mesh[1])
    alpha = rng.uniform(-0.3 * ext[0], 1.3 * ext[0], n)
    beta = rng.uniform(-0.3 * ext[1], 1.3 * ext[1], n)
    top = rng.uniform(1, 30, n)
    bot = rng.uniform(0, 10, n)
    swap = bot > top
    top[swap], bot[swap] = bot[swap], top[swap]
    dia = rng.uniform(0.05, 20, n)
    dia[rng.random(n) < 0.05] = 1e-6
    base_top = np.where(rng.random((nx, ny)) < 0.1, rng.uniform(-2, 15, (nx, ny)), 0.0)
    base_top[rng.random((nx, ny)) < 0.02] = np.nan
    base_bot = np.where(rng.random((nx, ny)) < 0.1, rng.uniform(-1, 5, (nx, ny)), 0.0)
    ic = (np.arange(nx) + 0.5) * mesh[0]
    jc = (np.arange(ny) + 0.5) * mesh[1]
    return base_top, base_bot, alpha, beta, top, bot, dia, mesh, ic, jc


def _both(case):
    base_top, base_bot, *rest = case
    old_t, old_b = base_top.copy(), base_bot.copy()
    new_t, new_b = base_top.copy(), base_bot.copy()
    _legacy_point_crowns(old_t, old_b, *rest)
    _rasterize_point_crowns(new_t, new_b, *rest)
    return old_t, old_b, new_t, new_b


@pytest.mark.parametrize("seed", range(8))
def test_batched_crowns_bit_identical_to_loop(seed):
    old_t, old_b, new_t, new_b = _both(_random_case(seed))
    np.testing.assert_array_equal(new_t, old_t)
    np.testing.assert_array_equal(new_b, old_b)
    assert np.isnan(old_t).any()  # NaN base cells are part of the fixture


def test_tiny_batches_match(monkeypatch):
    monkeypatch.setattr(canopy_mod, "_CROWN_CHUNK_CELLS", 7)
    old_t, old_b, new_t, new_b = _both(_random_case(99, n=150))
    np.testing.assert_array_equal(new_t, old_t)
    np.testing.assert_array_equal(new_b, old_b)


def test_tree_with_no_cell_in_crown_leaves_negative_base_untouched():
    # A crown smaller than the distance to any cell centre writes nothing,
    # so a negative base value is not lifted to 0.0.
    base = np.full((5, 5), -1.0)
    args = (np.array([2.0]), np.array([2.0]), np.array([10.0]), np.array([2.0]),
            np.array([0.01]), (2.0, 2.0), (np.arange(5) + 0.5) * 2.0, (np.arange(5) + 0.5) * 2.0)
    t, b = base.copy(), base.copy()
    _rasterize_point_crowns(t, b, *args)
    np.testing.assert_array_equal(t, base)
    np.testing.assert_array_equal(b, base)
    lt, lb = base.copy(), base.copy()
    _legacy_point_crowns(lt, lb, *args)
    np.testing.assert_array_equal(lt, base)
    np.testing.assert_array_equal(lb, base)


def test_non_contiguous_grids_are_updated():
    case = _random_case(5, n=120)
    base_top, base_bot, *rest = case
    old_t, old_b = base_top.copy(), base_bot.copy()
    _legacy_point_crowns(old_t, old_b, *rest)
    new_t = np.asfortranarray(base_top.copy())
    new_b = np.asfortranarray(base_bot.copy())
    _rasterize_point_crowns(new_t, new_b, *rest)
    np.testing.assert_array_equal(new_t, old_t)
    np.testing.assert_array_equal(new_b, old_b)


def test_public_function_points_and_polygons_rotated_rect():
    lon0, lat0 = 139.70, 35.68
    rect = [(lon0, lat0), (lon0 + 0.003, lat0 + 0.001), (lon0 + 0.002, lat0 + 0.004),
            (lon0 - 0.001, lat0 + 0.003)]
    rng = np.random.default_rng(4)
    n = 120
    pts = [Point(lon0 + rng.uniform(-0.001, 0.003), lat0 + rng.uniform(0, 0.004)) for _ in range(n)]
    bot = rng.uniform(0, 6, n)
    bot[::7] = np.nan
    gdf = gpd.GeoDataFrame(
        {"top_height": rng.uniform(2, 20, n), "bottom_height": bot,
         "crown_diameter": rng.uniform(2, 14, n), "geometry_type": "point"},
        geometry=pts, crs="EPSG:4326")
    poly = gpd.GeoDataFrame(
        {"top_height": [12.0], "bottom_height": [3.0], "crown_diameter": [0.0],
         "geometry_type": ["polygon"]},
        geometry=[box(lon0 + 0.0005, lat0 + 0.001, lon0 + 0.0015, lat0 + 0.002)], crs="EPSG:4326")
    full = gpd.GeoDataFrame(
        __import__("pandas").concat([gdf, poly], ignore_index=True), crs="EPSG:4326")

    new_top, new_bot = create_canopy_grids_from_tree_gdf(full, 3.0, rect)
    orig = canopy_mod._rasterize_point_crowns
    try:
        canopy_mod._rasterize_point_crowns = _legacy_point_crowns
        old_top, old_bot = create_canopy_grids_from_tree_gdf(full, 3.0, rect)
    finally:
        canopy_mod._rasterize_point_crowns = orig
    np.testing.assert_array_equal(new_top, old_top)
    np.testing.assert_array_equal(new_bot, old_bot)
    assert (new_top > 0).sum() > 20
