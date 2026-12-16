"""Guard the fingerprint helper of bench/run_hotpaths.py.

The fingerprint is what proves an optimization left outputs bit-identical,
so it must be deterministic and sensitive to dtype, shape and values.
"""
import importlib.util
from pathlib import Path

import numpy as np

_PATH = Path(__file__).resolve().parent.parent / "bench" / "run_hotpaths.py"


def _load():
    spec = importlib.util.spec_from_file_location("run_hotpaths", _PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_fingerprint_is_deterministic():
    fp = _load().fingerprint
    a = np.arange(12, dtype=np.float64).reshape(3, 4)
    assert fp(a) == fp(a.copy())
    assert fp([a, {"k": 1}]) == fp([a.copy(), {"k": 1}])


def test_fingerprint_detects_value_dtype_and_shape_changes():
    fp = _load().fingerprint
    a = np.arange(12, dtype=np.float64).reshape(3, 4)
    b = a.copy()
    b[1, 2] = np.nextafter(b[1, 2], np.inf)
    assert fp(a) != fp(b)
    assert fp(a) != fp(a.astype(np.float32))
    assert fp(a) != fp(a.reshape(4, 3))


def test_fingerprint_handles_object_arrays():
    fp = _load().fingerprint
    o = np.empty((2,), dtype=object)
    o[0] = [[0.0, 5.0]]
    o[1] = []
    p = o.copy()
    p[1] = [[0.0, 1.0]]
    assert fp(o) == fp(o.copy())
    assert fp(o) != fp(p)


def test_all_workloads_are_registered():
    mod = _load()
    assert {"building_grid", "network_interp", "voxelizer", "vi_map",
            "osm_parse", "h5_roundtrip"} <= set(mod.WORKLOADS)
