"""Guard the vectorized interpolate_points_along_line (ADR 0003).

The vectorized path must give bit-identical points to the original
per-point implementation (kept as _interpolate_points_along_line_legacy
for 3D lines), and the thread-local transformer cache must be safe under
the threading backend of gather_interpolation_points.
"""
import networkx as nx
import numpy as np
import pytest
import shapely
from shapely.geometry import LineString, Point

from voxcity.geoprocessor import network
from voxcity.geoprocessor.network import (
    _interpolate_points_along_line_legacy,
    gather_interpolation_points,
    interpolate_points_along_line,
)


def _random_lines(n=60, seed=0):
    rng = np.random.default_rng(seed)
    lines = []
    for _ in range(n):
        x, y = rng.uniform(-170, 170), rng.uniform(-60, 60)
        k = int(rng.integers(1, 7))
        steps = rng.uniform(-0.002, 0.002, size=(k, 2))
        coords = np.vstack([[x, y], np.array([x, y]) + np.cumsum(steps, axis=0)])
        lines.append(LineString(coords))
    return lines


def _xy(points):
    return np.array([(p.x, p.y) for p in points])


@pytest.mark.parametrize("interval", [1.0, 7.5, 10, 33.3])
def test_vectorized_matches_legacy_bit_for_bit(interval):
    for line in _random_lines():
        new = interpolate_points_along_line(line, interval)
        old = _interpolate_points_along_line_legacy(line, interval)
        assert len(new) == len(old)
        assert all(isinstance(p, Point) for p in new)
        np.testing.assert_array_equal(_xy(new), _xy(old))


def test_short_zero_and_empty_lines_keep_legacy_semantics():
    short = LineString([(139.7, 35.6), (139.70001, 35.6)])
    pts = interpolate_points_along_line(short, 100.0)
    assert [(p.x, p.y) for p in pts] == [(139.7, 35.6), (139.70001, 35.6)]
    zero = LineString([(1.0, 2.0), (1.0, 2.0)])
    assert [(p.x, p.y) for p in interpolate_points_along_line(zero, 5.0)] == [(1.0, 2.0)]
    assert interpolate_points_along_line(LineString(), 5.0) == []


def test_end_point_is_appended_exactly_once():
    line = LineString([(0.0, 0.0), (0.001, 0.0)])
    pts = interpolate_points_along_line(line, 10.0)
    merc_len = shapely.ops.transform(
        network._wgs84_mercator_transformers()[0].transform, line).length
    assert len(pts) == int(merc_len // 10.0) + 2
    np.testing.assert_allclose((pts[-1].x, pts[-1].y), (0.001, 0.0), atol=1e-12)


def test_3d_lines_use_legacy_path_and_keep_z():
    line = LineString([(139.7, 35.6, 1.0), (139.701, 35.6, 3.0)])
    pts = interpolate_points_along_line(line, 20.0)
    assert all(p.has_z for p in pts)
    np.testing.assert_array_equal(
        [p.coords[0] for p in pts],
        [p.coords[0] for p in _interpolate_points_along_line_legacy(line, 20.0)])


def test_threaded_gather_matches_sequential():
    G = nx.MultiDiGraph()
    for e, line in enumerate(_random_lines(40, seed=3)):
        G.add_node(2 * e, x=line.coords[0][0], y=line.coords[0][1])
        G.add_node(2 * e + 1, x=line.coords[-1][0], y=line.coords[-1][1])
        G.add_edge(2 * e, 2 * e + 1, geometry=line)
    seq = gather_interpolation_points(G, interval=5.0, n_jobs=1)
    par = gather_interpolation_points(G, interval=5.0, n_jobs=4)
    np.testing.assert_array_equal(seq["edge_id"], par["edge_id"])
    np.testing.assert_array_equal(seq["index_in_edge"], par["index_in_edge"])
    np.testing.assert_array_equal(_xy(seq.geometry), _xy(par.geometry))
