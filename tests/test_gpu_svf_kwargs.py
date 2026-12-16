"""V37 (ADR 0036): GPU get_sky_view_factor_map honours the CPU keyword set.

Before: N_rays (CPU spelling) was ignored and elevation_min/max_degrees
raised "got multiple values for keyword argument".
"""
import warnings

import numpy as np
import pytest

from tests.conftest import make_city

pytestmark = pytest.mark.gpu


@pytest.fixture(scope="module")
def gpu():
    pytest.importorskip("taichi")
    import voxcity.simulator_gpu.visibility.integration as mod
    return mod


@pytest.fixture
def city():
    c = make_city(shape=(10, 10, 10), meshsize=2.0)
    c.voxels.classes[:, :, 0] = 1
    c.voxels.classes[4:6, 4:6, 1:6] = -3
    c.voxels.classes[1:3, 6:8, 1:4] = -2
    return c


def test_elevation_range_kwargs_no_longer_crash_and_are_honoured(gpu, city):
    default = gpu.get_sky_view_factor_map(city, N_azimuth=12, N_elevation=6)
    explicit = gpu.get_sky_view_factor_map(
        city, N_azimuth=12, N_elevation=6, elevation_min_degrees=0, elevation_max_degrees=90)
    np.testing.assert_array_equal(default, explicit)
    raised = gpu.get_sky_view_factor_map(
        city, N_azimuth=12, N_elevation=6, elevation_min_degrees=30)
    assert raised.shape == default.shape
    assert not np.allclose(raised, default, equal_nan=True)


def test_uppercase_n_rays_is_used_like_lowercase(gpu, city):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        upper = gpu.get_sky_view_factor_map(city, ray_sampling="fibonacci", N_rays=8)
    assert not [w for w in rec if "unknown keyword" in str(w.message)]
    lower = gpu.get_sky_view_factor_map(city, ray_sampling="fibonacci", n_rays=8)
    many = gpu.get_sky_view_factor_map(city, ray_sampling="fibonacci", N_rays=400)
    np.testing.assert_array_equal(upper, lower)
    assert not np.allclose(upper, many, equal_nan=True)


def test_default_call_is_unchanged(gpu, city):
    """Default arguments reproduce the exact pre-V37 call into get_view_index_gpu."""
    new = gpu.get_sky_view_factor_map(city)
    old = gpu.get_view_index_gpu(
        city, mode="sky", view_point_height=1.5, n_azimuth=120, n_elevation=20,
        elevation_min_degrees=0.0, elevation_max_degrees=90.0, tree_k=0.6, tree_lad=1.0,
        show_plot=False, colormap="BuPu_r", computation_mask=None,
        include_building_roofs=False)
    np.testing.assert_array_equal(new, old)


def test_gpu_svf_tracks_cpu_with_fibonacci_rays(gpu, city):
    from voxcity.simulator.visibility.view import get_sky_view_factor_map as cpu_svf
    kw = dict(ray_sampling="fibonacci", N_rays=200, tree_k=0.6)
    g = gpu.get_sky_view_factor_map(city, **kw)
    c = cpu_svf(city, show_plot=False, **kw)
    both = np.isfinite(g) & np.isfinite(c)
    assert both.sum() > 50
    # ray marching vs DDA differ slightly (ADR 0026); same rays -> close maps
    assert np.nanmean(np.abs(g[both] - c[both])) < 0.05
