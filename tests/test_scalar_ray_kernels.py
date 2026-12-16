"""JIT differential test: scalar-argument ray kernels vs the old allocating ones (ADR 0015).

conftest disables numba JIT, and the change only matters once compiled, so the
comparison runs in a subprocess with JIT on.
"""
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np

_ROOT = Path(__file__).resolve().parent.parent

_SCRIPT = textwrap.dedent("""
    import numpy as np
    from tests import _legacy_alloc_kernels as old
    from voxcity.geoprocessor.mesh import create_voxel_mesh
    from voxcity.simulator.visibility.view import (
        _compute_view_factor_faces_chunk, _prepare_masks_for_view,
        _ray_visibility_contrib, _ray_visibility_contrib_xyz)
    from voxcity.simulator.solar.radiation import (
        compute_cumulative_solar_irradiance_faces_masked_timeseries,
        _trace_direct_masked, _trace_direct_masked_xyz)
    from voxcity.simulator.common.raytracing import _trace_ray, _trace_ray_xyz
    from voxcity.simulator.common.geometry import _generate_ray_directions_grid

    rng = np.random.default_rng(3)
    v = np.zeros((18, 16, 12), dtype=np.int8)
    v[:, :, 0] = 1
    for _ in range(6):
        x, y = rng.integers(0, 14, 2)
        v[x:x + 3, y:y + 2, 1:rng.integers(3, 11)] = -3
    v[2:5, 12:15, 3:7] = -2
    ms = 2.0
    mesh = create_voxel_mesh(v, -3, ms, mesh_type='open_air')
    fc = mesh.triangles_center.astype(np.float64)
    fn = mesh.face_normals.astype(np.float64)
    dirs = _generate_ray_directions_grid(12, 4, 0.0, 90.0).astype(np.float64)
    gb = np.array([[0, 0, 0], list(v.shape)], dtype=np.float64) * ms
    for tv, inc in (((0,), False), ((-3,), True), ((-2,), True)):
        t, tg, al, op = _prepare_masks_for_view(v, tv, inc)
        tt = bool((-2 in tv) and inc)
        a = _compute_view_factor_faces_chunk(fc, fn, dirs, t, tg, al, op, ms, 0.55, 0.01, gb, ms * 0.05, inc, tt)
        b = old.legacy_view_factor_faces_chunk(fc, fn, dirs, t, tg, al, op, ms, 0.55, 0.01, gb, ms * 0.05, inc, tt)
        assert np.array_equal(a, b, equal_nan=True), (tv, inc)
        assert np.nanmax(b) > 0
    T = 40
    az = np.linspace(-0.5, 3.5, T); el = np.linspace(-0.2, 1.3, T)
    sd = np.column_stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    dni = np.linspace(0, 800, T); dhi = np.linspace(20, 150, T)
    tree = v == -2; opq = (v != 0) & (v != -2)
    svf = rng.uniform(0, 1, len(fc))
    args = (fc, fn, svf, sd, dni, dhi, tree, opq, ms, 0.55, 0.0, 0.0, 0.0,
            gb[1, 0], gb[1, 1], gb[1, 2], ms * 0.05, 3, T - 2, 0.5)
    new_ts = compute_cumulative_solar_irradiance_faces_masked_timeseries(*args)
    old_ts = old.legacy_faces_timeseries(*args)
    for x, y in zip(new_ts, old_ts):
        assert np.array_equal(x, y, equal_nan=True)
    assert np.nanmax(old_ts[0]) > 0
    # Array wrappers stay equal to their scalar forms.
    for k in range(50):
        o = rng.uniform(1, 10, 3); d = rng.normal(size=3); g = rng.uniform(1, 10, 3)
        assert _ray_visibility_contrib(o, d, t, tg, al, op, 0.55, 0.01, False, False) == \
            _ray_visibility_contrib_xyz(o[0], o[1], o[2], d[0], d[1], d[2], t, tg, al, op, 0.55, 0.01, False, False)
        assert _trace_direct_masked(tree, opq, o, d, 0.55) == \
            _trace_direct_masked_xyz(tree, opq, o[0], o[1], o[2], d[0], d[1], d[2], 0.55)
        assert _trace_ray(tree, opq, o, g, 0.55, 0.01) == \
            _trace_ray_xyz(tree, opq, o[0], o[1], o[2], g[0], g[1], g[2], 0.55, 0.01)
    print("ok")
""")


def test_scalar_kernels_bit_identical_under_jit(tmp_path):
    env = dict(os.environ, NUMBA_DISABLE_JIT="0", NUMBA_CACHE_DIR=str(tmp_path / "numba_cache"))
    env["PYTHONPATH"] = os.pathsep.join([str(_ROOT), str(_ROOT / "src"), env.get("PYTHONPATH", "")])
    proc = subprocess.run([sys.executable, "-c", _SCRIPT], env=env, capture_output=True,
                          text=True, timeout=900, cwd=str(_ROOT))
    assert proc.returncode == 0, proc.stderr[-3000:]
    assert proc.stdout.strip().endswith("ok")


def test_legacy_copies_still_run_without_jit():
    # Under the suite's NUMBA_DISABLE_JIT=1 the copies are plain Python; a tiny
    # call keeps them importable and in sync with their helpers' signatures.
    from tests import _legacy_alloc_kernels as old
    v = np.zeros((4, 4, 4), dtype=np.bool_)
    out = old.legacy_view_factor_faces_chunk(
        np.array([[3.0, 3.0, 1.0]]), np.array([[0.0, 0.0, 1.0]]), np.array([[0.0, 0.0, 1.0]]),
        v, v, ~v, v, 2.0, 0.5, 0.01, np.array([[0, 0, 0], [8.0, 8.0, 8.0]]), 0.1, False, False)
    assert out.shape == (1,)
