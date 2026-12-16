"""Characterization tests for the last untested public entry points (V26)."""
import sys

import numpy as np
import pytest

from tests.conftest import make_city
from tests.test_untested_entry_points import _scene


def test_bbox_from_vertices_covers_any_vertex_order():
    from voxcity.geoprocessor.raster.core import bbox_from_vertices

    b = bbox_from_vertices([(139.2, 35.1), (139.0, 35.0), (139.1, 35.3)])
    assert b.bounds == (139.0, 35.0, 139.2, 35.3)


def test_lazy_import_defers_and_fails_fast():
    from voxcity.utils.lazy import lazy_import

    assert lazy_import("json") is sys.modules["json"]
    with pytest.raises(ModuleNotFoundError):
        lazy_import("voxcity_no_such_module_xyz")
    name = "colorsys"
    saved = sys.modules.pop(name, None)
    try:
        mod = lazy_import(name)
        assert sys.modules[name] is mod
        assert mod.rgb_to_hsv(1.0, 0.0, 0.0) == (0.0, 1.0, 1.0)
    finally:
        if saved is not None:
            sys.modules[name] = saved


def test_clear_download_cache_removes_files_only(tmp_path, monkeypatch):
    from voxcity.utils import cache

    monkeypatch.setenv("VOXCITY_CACHE_DIR", str(tmp_path))
    d = cache.get_cache_dir()
    assert d == tmp_path / "downloads"
    (d / "a.pkl").write_bytes(b"x")
    (d / "a.meta.json").write_text("{}")
    (d / "sub").mkdir()
    assert cache.clear_download_cache() == 2
    assert [p.name for p in d.iterdir()] == ["sub"]
    assert cache.clear_download_cache() == 0


def _city():
    v, ids = _scene()
    v[2:4, 4:6, 1:3] = -2
    city = make_city(shape=v.shape, meshsize=2.0)
    city.voxels.classes = v
    city.buildings.ids = ids
    return city


@pytest.mark.parametrize("tv,inc", [((0,), False), ((-2,), True), ((-3,), True)])
def test_surface_view_factor_standard_path_tracks_fast_path(tv, inc):
    """compute_view_factor_for_all_faces is the fallback when the fast path fails.

    The two paths rotate the hemisphere into the face frame with different
    tangent bases, so individual samples differ; masks must match exactly and
    values agree to sampling noise.
    """
    from voxcity.simulator.visibility import view

    kw = dict(target_values=tv, inclusion_mode=inc, N_azimuth=36, N_elevation=9)
    city = _city()
    a = np.asarray(view.get_surface_view_factor(city, fast_path=True, **kw).metadata["view_factor_values"])
    b = np.asarray(view.get_surface_view_factor(city, fast_path=False, **kw).metadata["view_factor_values"])
    np.testing.assert_array_equal(np.isnan(a), np.isnan(b))
    assert np.nanmax(np.abs(a - b)) < 0.15
    assert abs(np.nanmean(a) - np.nanmean(b)) < 0.03


def test_compute_view_factor_for_all_faces_open_sky_roof_is_one():
    from voxcity.simulator.visibility.view import (
        _generate_ray_directions_grid, compute_view_factor_for_all_faces)

    vox = np.zeros((6, 6, 6), dtype=np.int8)
    vox[:, :, 0] = 1
    dirs = _generate_ray_directions_grid(12, 4, 0.0, 90.0)
    bounds = np.array([[0, 0, 0], [6, 6, 6]], float)
    vals = compute_view_factor_for_all_faces(
        np.array([[3.0, 3.0, 1.0], [0.0, 3.0, 2.0]]), np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0]]),
        dirs, vox, 1.0, 0.6, 1.0, (0,), False, bounds, 0.05)
    assert vals[0] == pytest.approx(1.0)
    assert np.isnan(vals[1])  # vertical face on the domain boundary
