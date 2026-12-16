"""JIT-vs-interpreter parity for numba kernels the offline suite never compiles.

tests/conftest.py sets NUMBA_DISABLE_JIT=1, and a VOXCITY_TEST_JIT=1 run showed
five dispatchers that no test compiles: the roof-observer helper
(_precompute_observer_top_z) and the landmark ray/face kernels. A typing error
in any of them would only surface for users. This test runs one script twice in
subprocesses, once compiled and once interpreted, and requires the same output.
"""
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np

_SRC = str(Path(__file__).resolve().parent.parent / "src")

_SCRIPT = textwrap.dedent("""
    import json
    import numpy as np
    from voxcity.simulator.common import raytracing as R
    from voxcity.simulator.visibility import landmark as L

    v = np.zeros((10, 10, 9), dtype=np.int32)
    v[:, :, 0] = 1
    v[4:7, 4:7, 1:6] = -3
    v[8, 8, 1:4] = -2
    v[2, 8, 1:7] = -30
    out = {}
    out["top_z"] = R._precompute_observer_top_z(v).tolist()
    rays = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.5], [0.0, 1.0, 0.5], [-1.0, -1.0, 0.7]])
    rays /= np.linalg.norm(rays, axis=1)[:, None]
    t, tg, a, b = R._prepare_masks_for_vi(v, (0,), False)
    vi = R._compute_vi_map_generic_fast(v, rays, 1, 1.0, 0.6, 1.0, t, tg, a, b, False, False, True)
    out["vi_roofs"] = np.nan_to_num(vi, nan=-1.0).tolist()
    op = np.array([-3, 1], dtype=np.int32)
    out["trace"] = bool(L.trace_ray_to_target(v, np.array([1.0, 1.0, 2.0]), np.array([2.0, 8.0, 5.0]), op))
    lp = np.argwhere(v == -30).astype(np.float64)
    out["all"] = int(L.compute_visibility_to_all_landmarks(np.array([1.0, 1.0, 2.0]), lp, v, op))
    fc = np.array([[3.5, 5.5, 3.0], [7.0, 5.5, 3.0], [5.5, 3.5, 3.0]])
    fn = np.array([[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
    tt, oo = L._prepare_voxel_classes(v, -30)
    gb = np.array([[0, 0, 0], [10, 10, 9]], dtype=np.float64)
    out["faces"] = np.nan_to_num(
        L._compute_all_faces_progress(fc, fn, lp, tt, oo, 1.0, 0.5, 0.01, gb, 0.05), nan=-1.0).tolist()
    print("RESULT" + json.dumps(out))
""")


def _run(tmp_path, disable_jit):
    env = dict(os.environ, NUMBA_DISABLE_JIT=disable_jit, NUMBA_CACHE_DIR=str(tmp_path / "numba_cache"))
    env["PYTHONPATH"] = _SRC + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run([sys.executable, "-c", _SCRIPT], env=env, capture_output=True,
                          text=True, timeout=900)
    assert proc.returncode == 0, proc.stderr[-3000:]
    line = [ln for ln in proc.stdout.splitlines() if ln.startswith("RESULT")][-1]
    return json.loads(line[len("RESULT"):])


def test_uncovered_kernels_match_between_jit_and_interpreter(tmp_path):
    jit = _run(tmp_path, "0")
    ref = _run(tmp_path, "1")
    assert jit["top_z"] == ref["top_z"]
    assert jit["trace"] == ref["trace"] and jit["all"] == ref["all"]
    # fastmath kernels: allow float rounding differences only.
    np.testing.assert_allclose(jit["vi_roofs"], ref["vi_roofs"], rtol=0, atol=1e-9)
    np.testing.assert_allclose(jit["faces"], ref["faces"], rtol=0, atol=1e-9)
    # The fixture must exercise real geometry, not all-NaN maps.
    assert max(max(r) for r in ref["vi_roofs"]) > 0
    assert max(max(r) for r in ref["top_z"]) > 0
