"""Regression test for the view-index fast path under numba JIT (ADR 0010).

The suite runs with NUMBA_DISABLE_JIT=1, where numba typing never happens,
so this test compiles the kernel in a subprocess with JIT enabled. Before
the fix, passing the documented 1-D np.zeros(1) placeholders for unused
masks raised a TypingError in nopython mode, and get_view_index silently
fell back to the slow generic kernel on every call.
"""
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np

from voxcity.simulator.common.raytracing import _MASK_PLACEHOLDER, _as_mask3d

_SRC = str(Path(__file__).resolve().parent.parent / "src")

_SCRIPT = textwrap.dedent("""
    import numpy as np
    from voxcity.simulator.common.raytracing import (
        _compute_vi_map_generic_fast, _prepare_masks_for_vi)

    vox = np.zeros((6, 6, 8), dtype=np.int8)
    vox[:, :, 0] = 1
    vox[2:4, 2:4, 1:5] = -3
    vox[0, 5, 1:4] = -2
    rays = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.3], [0.0, -1.0, 0.5]])
    ph = np.zeros(1, dtype=np.bool_)
    for hv, inc in (((0,), False), ((-2, 2, 5, 6, 7, 8), True)):
        t, tg, a, b = _prepare_masks_for_vi(vox, hv, inc)
        out = _compute_vi_map_generic_fast(
            vox, rays, 0, 1.0, 0.6, 1.0, t,
            ph if tg is None else tg, ph if a is None else a, ph if b is None else b,
            inc, bool(inc and (-2 in hv)), False)
        assert out.shape == (6, 6)
    print("ok")
""")


def test_fast_kernel_compiles_with_1d_placeholders_under_jit(tmp_path):
    env = dict(os.environ, NUMBA_DISABLE_JIT="0", NUMBA_CACHE_DIR=str(tmp_path / "numba_cache"))
    env["PYTHONPATH"] = _SRC + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run([sys.executable, "-c", _SCRIPT], env=env, capture_output=True,
                          text=True, timeout=600)
    assert proc.returncode == 0, proc.stderr[-3000:]
    assert proc.stdout.strip().endswith("ok")


def test_as_mask3d_keeps_3d_masks_and_replaces_placeholders():
    m = np.zeros((2, 3, 4), dtype=np.bool_)
    assert _as_mask3d(m) is m
    assert _as_mask3d(np.zeros(1, dtype=np.bool_)) is _MASK_PLACEHOLDER
    assert _as_mask3d(None) is _MASK_PLACEHOLDER
    assert _MASK_PLACEHOLDER.shape == (1, 1, 1) and _MASK_PLACEHOLDER.dtype == np.bool_
