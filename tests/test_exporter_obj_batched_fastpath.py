"""Byte-identity tests for the batched OBJ export path (ADR 0018).

export_obj uses _export_faces_fast unless mesh_faces has been replaced; wrapping
mesh_faces forces the per-layer route, which is the reference here. The
numba greedy kernel is also compared rectangle by rectangle with the Python
generator, under JIT in a subprocess.
"""
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pytest

from voxcity.exporter import obj as obj_mod
from voxcity.exporter.obj import _greedy_rectangles, _greedy_rectangles_nb, export_obj

_ROOT = Path(__file__).resolve().parent.parent


def _export(out_dir, arr, voxel_size):
    export_obj(arr, str(out_dir), "city", voxel_size=voxel_size)
    return (out_dir / "city.obj").read_bytes(), (out_dir / "city.mtl").read_bytes()


def _both(tmp_path, monkeypatch, arr, voxel_size):
    assert obj_mod._fast_export_eligible(obj_mod.voxels_to_kji(arr), voxel_size) is (
        np.issubdtype(arr.dtype, np.integer))
    new = _export(tmp_path / "new", arr, voxel_size)
    real = obj_mod.mesh_faces
    monkeypatch.setattr(obj_mod, "mesh_faces", lambda *a, **k: real(*a, **k))
    old = _export(tmp_path / "old", arr, voxel_size)
    monkeypatch.undo()
    return new, old


def _city(shape, seed, dtype, values=(-3, -2, 1, 2, 5, 9, 11), fill=0.4):
    rng = np.random.default_rng(seed)
    arr = rng.choice(np.array(values), size=shape).astype(dtype)
    arr[rng.random(shape) > fill] = 0
    arr[1:5, 2:6, 0:4] = values[0]
    arr[6:, :3, 2:] = values[-1]
    return arr


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("dtype", [np.int8, np.int16, np.int32, np.int64])
@pytest.mark.parametrize("voxel_size", [1.0, 2, 0.7, 1e-3])
def test_bytes_identical_to_per_layer_route(tmp_path, monkeypatch, seed, dtype, voxel_size):
    arr = _city((10, 9, 8), seed, dtype)
    new, old = _both(tmp_path, monkeypatch, arr, voxel_size)
    assert new == old
    assert new[0].count(b"\nf ") > 10


def test_unsigned_values_and_single_voxel(tmp_path, monkeypatch):
    arr = _city((7, 6, 5), 9, np.uint8, values=(3, 200, 7))
    new, old = _both(tmp_path, monkeypatch, arr, 1.5)
    assert new == old
    one = np.zeros((3, 3, 3), dtype=np.int16)
    one[1, 1, 1] = -3
    new, old = _both(tmp_path / "one", monkeypatch, one, 1.0)
    assert new == old and new[0].count(b"\nv ") == 8


def test_empty_grid_and_float_fallback(tmp_path, monkeypatch):
    empty = np.zeros((4, 3, 2), dtype=np.int8)
    new, old = _both(tmp_path, monkeypatch, empty, 1.0)
    assert new == old
    f = _city((5, 5, 4), 2, np.float64, values=(-3.0, 1.0))
    new, old = _both(tmp_path / "f", monkeypatch, f, 1.0)
    assert new == old


def test_negative_or_zero_voxel_size_uses_legacy_route():
    a = np.ones((2, 2, 2), dtype=np.int8)
    assert not obj_mod._fast_export_eligible(a, -1.0)
    assert not obj_mod._fast_export_eligible(a, 0.0)
    assert not obj_mod._fast_export_eligible(a, None)
    assert not obj_mod._fast_export_eligible(a.astype(np.uint64), 1.0)


def test_numba_greedy_matches_generator_without_jit():
    rng = np.random.default_rng(4)
    for _ in range(20):
        m = rng.choice(np.array([0, 0, 1, 2, -3]), size=tuple(rng.integers(1, 12, 2)))
        got = list(zip(*[x.tolist() for x in _greedy_rectangles_nb(m.astype(np.int64))]))
        ref = [(u, v, w, h, int(val)) for u, v, w, h, val in _greedy_rectangles(m)]
        assert got == ref


_SCRIPT = textwrap.dedent("""
    import numpy as np
    from voxcity.exporter.obj import _greedy_rectangles, _greedy_rectangles_nb
    rng = np.random.default_rng(8)
    for _ in range(200):
        m = rng.choice(np.array([0, 0, 0, 1, 2, -3, 7]), size=tuple(rng.integers(1, 30, 2)))
        m[:rng.integers(0, m.shape[0] + 1), :rng.integers(0, m.shape[1] + 1)] = 2
        got = list(zip(*[x.tolist() for x in _greedy_rectangles_nb(m.astype(np.int64))]))
        ref = [(u, v, w, h, int(val)) for u, v, w, h, val in _greedy_rectangles(m)]
        assert got == ref
    print("ok")
""")


def test_numba_greedy_matches_generator_under_jit(tmp_path):
    env = dict(os.environ, NUMBA_DISABLE_JIT="0", NUMBA_CACHE_DIR=str(tmp_path / "nc"))
    env["PYTHONPATH"] = os.pathsep.join([str(_ROOT / "src"), env.get("PYTHONPATH", "")])
    proc = subprocess.run([sys.executable, "-c", _SCRIPT], env=env, capture_output=True,
                          text=True, timeout=600)
    assert proc.returncode == 0, proc.stderr[-3000:]
    assert proc.stdout.strip().endswith("ok")
