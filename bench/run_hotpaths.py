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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

# tests/conftest.py forces NUMBA_DISABLE_JIT=1 on import (for coverage).
# Import it first, then restore the caller's setting (default: JIT on) before
# numba is imported, exactly like bench/conftest.py does.
_pre_jit = os.environ.get("NUMBA_DISABLE_JIT")
import conftest as _tests_conftest  # noqa: E402,F401

os.environ["NUMBA_DISABLE_JIT"] = _pre_jit if _pre_jit is not None else "0"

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


def _synthetic_graph(n_edges=400, seed=7, lon0=139.70, lat0=35.68, spread=0.02):
    import networkx as nx
    from shapely.geometry import LineString

    rng = np.random.default_rng(seed)
    G = nx.MultiDiGraph()
    for e in range(n_edges):
        x = lon0 + rng.uniform(0, spread)
        y = lat0 + rng.uniform(0, spread)
        k = int(rng.integers(2, 6))
        steps = rng.uniform(-0.001, 0.001, size=(k, 2))
        coords = np.vstack([[x, y], np.array([x, y]) + np.cumsum(steps, axis=0)])
        G.add_node(2 * e, x=coords[0, 0], y=coords[0, 1])
        G.add_node(2 * e + 1, x=coords[-1, 0], y=coords[-1, 1])
        if e % 5 == 0:
            G.add_edge(2 * e, 2 * e + 1)  # no geometry: straight node-to-node line
        else:
            G.add_edge(2 * e, 2 * e + 1, geometry=LineString(coords))
    return G


def wl_edge_values():
    from voxcity.geoprocessor.network import vectorized_edge_values
    from voxcity.geoprocessor.raster.export import grid_to_geodataframe

    G = _synthetic_graph()
    rect = _rect_2km()
    grid = np.random.default_rng(14).uniform(0, 1, (200, 220))
    grid[::7, ::5] = np.nan
    polys = grid_to_geodataframe(grid, rect, 10.0)

    def run():
        vals = vectorized_edge_values(G, polys, value_col="value")
        keys = sorted(vals)
        return [repr(keys), np.array([vals[k] for k in keys], dtype=float)]
    return run


def wl_network_interp():
    from voxcity.geoprocessor.network import gather_interpolation_points

    G = _synthetic_graph()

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
    from voxcity.io import save_h5, load_h5

    make_city = _tests_conftest.make_city

    city = make_city(shape=(32, 32, 24), meshsize=2.0)
    tmp = Path(tempfile.mkdtemp(prefix="vox_bench_"))

    def run():
        p = tmp / "rt.h5"
        save_h5(p, city)
        loaded = load_h5(p)
        return [loaded.voxels.classes, loaded.buildings.heights]
    return run


def _synthetic_city(size=100, seed=0):
    """Voxel city from the voxelizer benchmark builders (seeded, no network)."""
    from bench.test_bench_voxelizer import _make_grids, VOXEL_SIZE
    from voxcity.generator.voxelizer import Voxelizer

    make_city = _tests_conftest.make_city
    grids = _make_grids(size=size, seed=seed)
    vox = Voxelizer(voxel_size=VOXEL_SIZE, land_cover_source="OpenStreetMap")
    classes = vox.generate_combined(*grids, print_class_info=False)
    city = make_city(shape=classes.shape, meshsize=VOXEL_SIZE)
    city.voxels.classes = classes
    city.dem.elevation = grids[4]
    return city


def wl_svf_map():
    from voxcity.simulator.visibility.view import get_sky_view_factor_map

    city = _synthetic_city()
    return lambda: get_sky_view_factor_map(city, show_plot=False)


def wl_global_solar():
    from voxcity.simulator.solar import get_global_solar_irradiance_map

    city = _synthetic_city()
    return lambda: get_global_solar_irradiance_map(
        city, 160.0, 45.0, 800.0, 120.0, show_plot=False)


def wl_cumulative_solar():
    """Hourly cumulative ground irradiance over March (744 h) from a synthetic EPW-like frame."""
    import pandas as pd
    from voxcity.simulator.solar.temporal import get_cumulative_global_solar_irradiance

    city = _synthetic_city()
    idx = pd.date_range("2019-01-01 00:00", periods=8760, freq="h")
    rng = np.random.default_rng(5)
    day = (idx.hour.values > 6) & (idx.hour.values < 18)
    df = pd.DataFrame({"DNI": np.where(day, rng.uniform(0, 800, 8760), 0.0),
                       "DHI": np.where(day, rng.uniform(0, 200, 8760), 0.0)}, index=idx)
    kw = dict(start_time="03-01 00:00:00", end_time="03-31 23:00:00", show_plot=False,
              N_azimuth=12, N_elevation=4)
    return lambda: get_cumulative_global_solar_irradiance(city, df, 139.7, 35.68, 9, **kw)


def wl_surface_vf():
    """Building-surface view factor on the 100x100 city (~195k faces, 240 rays/face)."""
    from voxcity.simulator.visibility.view import get_surface_view_factor

    city = _synthetic_city()

    def run():
        mesh = get_surface_view_factor(city, N_azimuth=30, N_elevation=8)
        return mesh.metadata["view_factor_values"]
    return run


def wl_export_obj():
    from voxcity.exporter.obj import export_obj

    city = _synthetic_city()
    out = Path(tempfile.mkdtemp(prefix="vox_bench_obj_"))

    def run():
        export_obj(city.voxels.classes, str(out), "city", voxel_size=2.0)
        return [(out / "city.obj").read_bytes(), (out / "city.mtl").read_bytes()]
    return run


def _rect_2km():
    lon0, lat0 = 139.70, 35.68
    return [(lon0, lat0), (lon0 + 0.022, lat0), (lon0 + 0.022, lat0 + 0.018), (lon0, lat0 + 0.018)]


def wl_building_grid_raster():
    """Default (non-precise, rasterio) building path on 5000 footprints."""
    import geopandas as gpd
    from shapely.geometry import box
    from voxcity.geoprocessor.raster import create_building_height_grid_from_gdf_polygon

    rect = _rect_2km()
    rng = np.random.default_rng(3)
    n = 5000
    x = rng.uniform(rect[0][0], rect[1][0], n)
    y = rng.uniform(rect[0][1], rect[2][1], n)
    d = rng.uniform(0.00005, 0.0002, n)
    gdf = gpd.GeoDataFrame(
        {"height": rng.uniform(3, 60, n), "min_height": rng.uniform(0, 3, n),
         "id": np.arange(n), "is_inner": rng.random(n) < 0.02},
        geometry=[box(a, b, a + e, b + e) for a, b, e in zip(x, y, d)], crs="EPSG:4326")

    def run():
        h, mh, ids, _ = create_building_height_grid_from_gdf_polygon(
            gdf, 5.0, rect, overlapping_footprint=False)
        return [h, mh, ids]
    return run


def wl_veg_grid():
    import geopandas as gpd
    from shapely.geometry import box
    from voxcity.geoprocessor.raster.canopy import create_vegetation_height_grid_from_gdf_polygon

    rect = _rect_2km()
    rng = np.random.default_rng(11)
    n = 1500
    x = rng.uniform(rect[0][0], rect[1][0], n)
    y = rng.uniform(rect[0][1], rect[2][1], n)
    s = rng.uniform(0.0001, 0.0006, n)
    gdf = gpd.GeoDataFrame({"height": rng.uniform(2, 25, n)},
                           geometry=[box(a, b, a + d, b + d) for a, b, d in zip(x, y, s)],
                           crs="EPSG:4326")
    return lambda: create_vegetation_height_grid_from_gdf_polygon(gdf, 5.0, rect)


def wl_tree_canopy():
    """Point-tree ellipsoid crowns: 8000 trees, some off-grid, swapped or NaN heights."""
    import geopandas as gpd
    from shapely.geometry import Point
    from voxcity.geoprocessor.raster.canopy import create_canopy_grids_from_tree_gdf

    rect = _rect_2km()
    rng = np.random.default_rng(21)
    n = 8000
    x = rng.uniform(rect[0][0] - 0.001, rect[1][0] + 0.001, n)
    y = rng.uniform(rect[0][1] - 0.001, rect[2][1] + 0.001, n)
    top = rng.uniform(3, 25, n)
    bot = rng.uniform(0, 8, n)
    bot[rng.random(n) < 0.05] = np.nan
    gdf = gpd.GeoDataFrame(
        {"top_height": top, "bottom_height": bot, "crown_diameter": rng.uniform(2, 16, n),
         "geometry_type": "point"},
        geometry=[Point(a, b) for a, b in zip(x, y)], crs="EPSG:4326")
    return lambda: list(create_canopy_grids_from_tree_gdf(gdf, 2.0, rect))


def wl_dem_grid():
    import geopandas as gpd
    from shapely.geometry import Point
    from voxcity.geoprocessor.raster.canopy import create_dem_grid_from_gdf_polygon

    rect = _rect_2km()
    rng = np.random.default_rng(12)
    gx, gy = np.meshgrid(np.linspace(rect[0][0], rect[1][0], 60),
                         np.linspace(rect[0][1], rect[2][1], 50))
    gdf = gpd.GeoDataFrame({"elevation": rng.uniform(0, 40, gx.size)},
                           geometry=[Point(a, b) for a, b in zip(gx.ravel(), gy.ravel())],
                           crs="EPSG:4326")
    return lambda: create_dem_grid_from_gdf_polygon(gdf, 5.0, rect)


def wl_grid_to_gdf():
    from voxcity.geoprocessor.raster.export import grid_to_geodataframe, grid_to_point_geodataframe

    rect = _rect_2km()
    grid = np.random.default_rng(13).uniform(0, 1, (400, 440))

    def run():
        poly = grid_to_geodataframe(grid, rect, 5.0)
        pts = grid_to_point_geodataframe(grid, rect, 5.0)
        import shapely
        return [shapely.get_coordinates(poly.geometry.values), poly["value"].to_numpy(),
                shapely.get_coordinates(pts.geometry.values), pts["value"].to_numpy()]
    return run


WORKLOADS = {
    "building_grid": wl_building_grid,
    "network_interp": wl_network_interp,
    "voxelizer": wl_voxelizer,
    "vi_map": wl_vi_map,
    "osm_parse": wl_osm_parse,
    "h5_roundtrip": wl_h5_roundtrip,
    "svf_map": wl_svf_map,
    "global_solar": wl_global_solar,
    "export_obj": wl_export_obj,
    "surface_vf": wl_surface_vf,
    "cumulative_solar": wl_cumulative_solar,
    "building_grid_raster": wl_building_grid_raster,
    "veg_grid": wl_veg_grid,
    "dem_grid": wl_dem_grid,
    "grid_to_gdf": wl_grid_to_gdf,
    "edge_values": wl_edge_values,
    "tree_canopy": wl_tree_canopy,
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
