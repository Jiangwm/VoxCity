"""Differential test: replace_nan_in_nested vs its pre-V17 implementation (ADR 0017)."""
import math

import numpy as np
import pytest

from voxcity.generator.voxelizer import replace_nan_in_nested


def _legacy(arr, replace_value=10.0):
    if not isinstance(arr, np.ndarray):
        return arr

    result = np.empty_like(arr, dtype=object)
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            cell = arr[i, j]
            if cell is None or (isinstance(cell, list) and len(cell) == 0):
                result[i, j] = []
            elif isinstance(cell, list):
                new_cell = []
                for segment in cell:
                    if isinstance(segment, (list, np.ndarray)):
                        if isinstance(segment, np.ndarray):
                            new_segment = np.where(np.isnan(segment), replace_value, segment).tolist()
                        else:
                            new_segment = [replace_value if (isinstance(v, float) and np.isnan(v)) else v for v in segment]
                        new_cell.append(new_segment)
                    else:
                        new_cell.append(segment)
                result[i, j] = new_cell
            else:
                result[i, j] = cell
    return result


def _same(a, b):
    if isinstance(a, (float, np.floating)) and type(a) is type(b) and a != a and b != b:
        return True
    if isinstance(a, (list, tuple)):
        return type(a) is type(b) and len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray):
        return isinstance(b, np.ndarray) and np.array_equal(a, b, equal_nan=True)
    return type(a) is type(b) and a == b


def _grid(seed, shape=(9, 7), order="C"):
    rng = np.random.default_rng(seed)
    g = np.empty(shape, dtype=object, order=order)
    choices = [
        lambda: None, lambda: [], lambda: 3.5, lambda: "x",
        lambda: [[0.0, float(rng.uniform(3, 30))]],
        lambda: [[float("nan"), 12.0], [15.0, np.float64("nan")]],
        lambda: [np.array([np.nan, 4.0]), [1, 2], 7],
        lambda: [[np.float32("nan"), 1.0]],
        lambda: [(1.0, float("nan"))],
    ]
    for idx in np.ndindex(shape):
        g[idx] = choices[int(rng.integers(len(choices)))]()
    return g


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("order", ["C", "F"])
def test_matches_legacy(seed, order):
    g = _grid(seed, order=order)
    new = replace_nan_in_nested(g, 10.0)
    old = _legacy(g, 10.0)
    assert new.shape == old.shape and new.dtype == old.dtype
    assert new.flags.c_contiguous == old.flags.c_contiguous
    for idx in np.ndindex(g.shape):
        assert _same(new[idx], old[idx]), (idx, new[idx], old[idx])


def test_empty_cells_are_fresh_lists_and_input_untouched():
    g = np.empty((2, 2), dtype=object)
    for idx in np.ndindex(g.shape):
        g[idx] = None
    g[0, 1] = [[float("nan"), 2.0]]
    out = replace_nan_in_nested(g, -1.0)
    assert out[0, 0] == [] and out[0, 0] is not out[1, 1]
    assert out[0, 1] == [[-1.0, 2.0]]
    assert math.isnan(g[0, 1][0][0])


def test_numeric_and_non_array_inputs():
    f = np.array([[1.0, np.nan]])
    new, old = replace_nan_in_nested(f), _legacy(f)
    assert new.dtype == object and _same(new[0, 0], old[0, 0]) and math.isnan(new[0, 1])
    assert replace_nan_in_nested([1, 2]) == [1, 2]
    e = np.empty((0, 3), dtype=object)
    assert replace_nan_in_nested(e).shape == (0, 3)
    t = np.empty((2, 2, 2), dtype=object)
    t[...] = 1
    assert np.array_equal(replace_nan_in_nested(t), _legacy(t))
