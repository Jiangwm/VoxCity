"""Reproducible hot-path benchmark with output fingerprints.

Usage::

    python bench/run_hotpaths.py [--repeat 7] [--only NAME ...] [--json out.json]

Each workload is fixed (seeded synthetic data, no network). For every workload
the script reports the median / min wall time over --repeat runs (after one
untimed warm-up that also triggers numba JIT compilation) and a SHA-256
fingerprint of the numerical output, so a performance change can be checked
for bit-identical results by comparing fingerprints before and after.

The pytest-benchmark suite in bench/test_bench_*.py stays the CI entry
point; this script reuses its data builders and adds fingerprints plus
workloads that are not covered there.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("NUMBA_DISABLE_JIT", "0")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import numpy as np  # noqa: E402


def _fp_update(h, obj) -> None:
    """Feed an output object into a hash in a type-stable way."""
    if isinstance(obj, np.ndarray):
        if obj.dtype == object:
            h.update(repr(obj.tolist()).encode())
        else:
            h.update(str(obj.dtype).encode())
            h.update(str(obj.shape).encode())
            h.update(np.ascontiguousarray(obj).tobytes())
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _fp_update(h, item)
    elif isinstance(obj, dict):
        h.update(json.dumps(obj, sort_keys=True, default=repr).encode())
    else:
        h.update(repr(obj).encode())


def fingerprint(obj) -> str:
    h = hashlib.sha256()
    _fp_update(h, obj)
    return h.hexdigest()[:16]


# --------------------------------------------------------------------------
# Workloads: each returns a zero-arg callable whose result is fingerprinted.
# --------------------------------------------------------------------------

def wl_building_grid():
    import geopandas as gpd
    from shapely.geometry import Polygon
    from voxcity.geoprocessor.raster import create_building_height_grid_from_gdf_polygon

    rng = np.random.default_rng(42)
    n = 1000
    polys = []
    for _ in range(n):
        x = rng.uniform(0.0, 0.009)
        y = rng.uniform(0.0, 0.009)
        d = 0.00015
        polys.append(Polygon([(x, y), (x + d, y), (x + d, y + d), (x, y + d)]))
    gdf = gpd.GeoDataFrame(
        {"height": rng.uniform(5, 60, n), "min_height": np.zeros(n),
         "id": np.arange(n), "is_inner": np.zeros(n, dtype=bool)},
        geometry=polys, crs="EPSG:4326",
    )
    rect = [(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.01)]

    def run():
        h, mh, ids, _ = create_building_height_grid_from_gdf_polygon(gdf, 5.0, rect)
        return [h, mh, ids]
    return run


def wl_network_interp():
    import networkx as nx
    from shapely.geometry import LineString
    from voxcity.geoprocessor.network import gather_interpolation_points

    rng = np.random.default_rng(7)
    G = nx.MultiDiGraph()
    lon0, lat0 = 139.70, 35.68
    n_edges = 400
    for e in range(n_edges):
        x = lon0 + rng.uniform(0, 0.02)
        y = lat0 + rng.uniform(0, 0.02)
        k = int(rng.integers(2, 6))
        steps = rng.uniform(-0.001, 0.001, size=(k, 2))
        coords = np.vstack([[x, y], np.array([x, y]) + np.cumsum(steps, axis=0)])
        G.add_node(2 * e, x=coords[0, 0], y=coords[0, 1])
        G.add_node(2 * e + 1, x=coords[-1, 0], y=coords[-1, 1])
        if e % 5 == 0:
            G.add_edge(2 * e, 2 * e + 1)  # no geometry: straight node-to-node line
        else:
            G.add_edge(2 * e, 2 * e + 1, geometry=LineString(coords))

    def run():
        gdf = gather_interpolation_points(G, interval=5.0, n_jobs=1)
        xy = np.array([(p.x, p.y) for p in gdf.geometry])
        return [gdf["edge_id"].to_numpy(), gdf["index_in_edge"].to_numpy(), xy]
    return run


def wl_voxelizer():
    from bench.test_bench_voxelizer import _make_grids, VOXEL_SIZE
    from voxcity.generator.voxelizer import Voxelizer

    grids = _make_grids()
    vox = Voxelizer(voxel_size=VOXEL_SIZE, land_cover_source="OpenStreetMap")
    return lambda: vox.generate_combined(*grids, print_class_info=False)


def wl_vi_map():
    from bench.test_bench_solar_cpu import _make_voxel_grid, VOXEL_SIZE
    from voxcity.simulator.common.geometry import _generate_ray_directions_grid
    from voxcity.simulator.common.raytracing import compute_vi_map_generic

    voxel_data = _make_voxel_grid()
    dirs = _generate_ray_directions_grid(
        N_azimuth=16, N_elevation=6, elevation_min_degrees=0, elevation_max_degrees=90)
    kw = dict(voxel_data=voxel_data, ray_directions=dirs, view_height_voxel=1,
              hit_values=(0,), meshsize=VOXEL_SIZE, tree_k=0.6, tree_lad=1.0,
              inclusion_mode=False, include_building_roofs=False)
    return lambda: compute_vi_map_generic(**kw)


def wl_osm_parse():
    from bench.test_bench_osm_parse import _make_osm_json
    from voxcity.downloader.osm import osm_json_to_geojson

    data = _make_osm_json()
    return lambda: osm_json_to_geojson(data)


def wl_h5_roundtrip():
    from conftest import make_city
    from voxcity.io import save_h5, load_h5

    city = make_city(shape=(32, 32, 24), meshsize=2.0)
    tmp = Path(tempfile.mkdtemp(prefix="vox_bench_"))

    def run():
        p = tmp / "rt.h5"
        save_h5(p, city)
        loaded = load_h5(p)
        return [loaded.voxels.classes, loaded.buildings.heights]
    return run


WORKLOADS = {
    "building_grid": wl_building_grid,
    "network_interp": wl_network_interp,
    "voxelizer": wl_voxelizer,
    "vi_map": wl_vi_map,
    "osm_parse": wl_osm_parse,
    "h5_roundtrip": wl_h5_roundtrip,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repeat", type=int, default=7)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)

    import logging
    logging.disable(logging.INFO)

    names = args.only or list(WORKLOADS)
    results = {}
    for name in names:
        run = WORKLOADS[name]()
        out = run()  # warm-up (JIT, caches)
        fp = fingerprint(out)
        times = []
        for _ in range(args.repeat):
            t0 = time.perf_counter()
            run()
            times.append(time.perf_counter() - t0)
        med = statistics.median(times)
        results[name] = {"median_ms": med * 1e3, "min_ms": min(times) * 1e3,
                         "repeat": args.repeat, "fingerprint": fp}
        print(f"{name:16s} median {med * 1e3:10.2f} ms  min {min(times) * 1e3:10.2f} ms  fp {fp}",
              flush=True)
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
