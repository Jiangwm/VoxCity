"""V33: the faster min_heights (de)serializers must match the legacy loops.

The legacy implementations are embedded verbatim (from commit c498fe6) and
compared on randomized and edge-case inputs (ADR 0032). The deserializer
also fixes the legacy ragged-tail read across cells (ADR 0033).
"""
import numpy as np
import pytest

from voxcity.io import _deserialize_min_heights, _serialize_min_heights


def _legacy_serialize(min_heights):
    flat_values = []
    offsets = [0]
    n_cols = 0
    for idx in np.ndindex(min_heights.shape):
        cell = min_heights[idx]
        if cell is None or (hasattr(cell, '__len__') and len(cell) == 0):
            offsets.append(offsets[-1])
            continue
        if not hasattr(cell, '__len__') and not hasattr(cell, '__iter__'):
            flat_values.append(float(cell))
            offsets.append(offsets[-1] + 1)
            n_cols = max(n_cols, 1)
            continue
        for item in cell:
            if hasattr(item, '__len__'):
                flat_values.extend(float(v) for v in item)
                n_cols = max(n_cols, len(item))
            else:
                flat_values.append(float(item))
                n_cols = max(n_cols, 1)
        n_added = len(flat_values) - offsets[-1]
        offsets.append(offsets[-1] + n_added)
    return (
        np.array(offsets, dtype=np.int64),
        np.array(flat_values, dtype=np.float64),
        n_cols,
    )


def _legacy_deserialize(offsets, values, n_cols, shape):
    arr = np.empty(shape, dtype=object)
    flat_idx = 0
    for idx in np.ndindex(shape):
        start = int(offsets[flat_idx])
        end = int(offsets[flat_idx + 1])
        count = end - start
        if count == 0:
            arr[idx] = []
        elif n_cols <= 1:
            arr[idx] = list(values[start:end])
        else:
            items = []
            for k in range(start, end, n_cols):
                items.append(tuple(values[k:k + n_cols]))
            arr[idx] = items
        flat_idx += 1
    return arr


def _clip_legacy_to_cells(arr, offsets, n_cols):
    """Legacy output with the ADR 0033 fix applied: in multi-column mode a
    ragged last tuple is cut at the cell end instead of reading the next cell.
    Non-ragged cells are untouched, so they must still match exactly."""
    if n_cols <= 1:
        return arr
    out = arr.copy()
    for i in range(out.size):
        cell = out.flat[i]
        count = int(offsets[i + 1] - offsets[i])
        if count and count % n_cols:
            cell = list(cell)
            cell[-1] = cell[-1][: count % n_cols]
            out.flat[i] = cell
    return out


def _random_cells(shape, seed, mixed):
    rng = np.random.default_rng(seed)
    a = np.empty(shape, dtype=object)
    for i in range(a.size):
        u = rng.random()
        if u < 0.4:
            a.flat[i] = []
        elif u < 0.7:
            a.flat[i] = [[0.0, float(rng.uniform(1, 60))]]
        elif u < 0.8:
            a.flat[i] = [(1.0, 5.0), [6.0, float(rng.uniform(7, 60))]]
        elif not mixed:
            a.flat[i] = [[np.float64(2.0), np.float32(9.5)]]
        elif u < 0.85:
            a.flat[i] = None
        elif u < 0.9:
            a.flat[i] = float(rng.uniform(0, 10))
        elif u < 0.95:
            a.flat[i] = (3.0, 4.0, 5.0)
        else:
            a.flat[i] = [np.nan, [1.0, np.inf, 2.0]]
    return a


def _assert_serialized_equal(a, b):
    np.testing.assert_array_equal(a[0], b[0])
    np.testing.assert_array_equal(a[1], b[1])
    assert a[0].dtype == b[0].dtype and a[1].dtype == b[1].dtype
    assert a[2] == b[2]


def _assert_cells_equal(new, old):
    assert new.shape == old.shape and new.dtype == old.dtype
    for x, y in zip(new.flat, old.flat):
        assert type(x) is type(y)
        assert len(x) == len(y)
        for p, q in zip(x, y):
            assert type(p) is type(q)
            if isinstance(p, tuple):
                assert all(type(s) is type(t) for s, t in zip(p, q))
                np.testing.assert_array_equal(np.array(p), np.array(q))
            else:
                np.testing.assert_array_equal(p, q)


@pytest.mark.parametrize("shape", [(1, 1), (7, 5), (40, 33), (0, 4), (3, 0), (4, 3, 2)])
@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("mixed", [False, True])
def test_serialize_matches_legacy(shape, seed, mixed):
    cells = _random_cells(shape, seed, mixed)
    _assert_serialized_equal(_serialize_min_heights(cells), _legacy_serialize(cells))


@pytest.mark.parametrize("shape", [(1, 1), (7, 5), (40, 33), (0, 4), (4, 3, 2)])
@pytest.mark.parametrize("seed", [0, 3])
@pytest.mark.parametrize("mixed", [False, True])
def test_deserialize_matches_legacy(shape, seed, mixed):
    cells = _random_cells(shape, seed, mixed)
    ser = _legacy_serialize(cells)
    _assert_cells_equal(_deserialize_min_heights(*ser, shape),
                        _clip_legacy_to_cells(_legacy_deserialize(*ser, shape), ser[0], ser[2]))


def test_deserialize_ragged_tail_and_single_column():
    offsets = np.array([0, 3, 3, 5], dtype=np.int64)
    values = np.arange(5, dtype=np.float64)
    for n_cols in (0, 1, 2):
        _assert_cells_equal(
            _deserialize_min_heights(offsets, values, n_cols, (3,)),
            _clip_legacy_to_cells(_legacy_deserialize(offsets, values, n_cols, (3,)), offsets, n_cols))


def test_ragged_tail_no_longer_reads_next_cell():
    """V34 regression (ADR 0033): the legacy loop leaked cell B into cell A."""
    cells = np.empty(2, dtype=object)
    cells[0] = [5.0, [1.0, 2.0]]   # 3 values, n_cols 2 -> ragged tail
    cells[1] = [[7.0, 8.0]]
    ser = _serialize_min_heights(cells)
    assert ser[2] == 2
    legacy = _legacy_deserialize(*ser, cells.shape)
    assert legacy[0][-1] == (2.0, 7.0)          # old: corrupted with B's 7.0
    fixed = _deserialize_min_heights(*ser, cells.shape)
    assert [tuple(map(float, t)) for t in fixed[0]] == [(5.0, 1.0), (2.0,)]
    assert [tuple(map(float, t)) for t in fixed[1]] == [(7.0, 8.0)]
    # Every value comes from its own cell: per-cell totals equal the offsets.
    for i, cell in enumerate(fixed):
        assert sum(len(t) for t in cell) == ser[0][i + 1] - ser[0][i]


def test_last_cell_ragged_tail_reads_nothing_past_values():
    cells = np.empty(1, dtype=object)
    cells[0] = [[1.0, 2.0, 3.0], 4.0]
    ser = _serialize_min_heights(cells)
    out = _deserialize_min_heights(*ser, cells.shape)
    assert [tuple(map(float, t)) for t in out[0]] == [(1.0, 2.0, 3.0), (4.0,)]


def test_deserialized_empty_cells_are_independent_lists():
    cells = np.empty((2, 2), dtype=object)
    for i in range(4):
        cells.flat[i] = []
    out = _deserialize_min_heights(*_serialize_min_heights(cells), cells.shape)
    out[0, 0].append([0.0, 1.0])
    assert [len(c) for c in out.flat] == [1, 0, 0, 0]
