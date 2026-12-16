"""Differential test for process_building_footprints_by_overlap (ADR 0005).

The optimized version replaces per-row iloc access with Python lists. The
reference below is the verbatim pre-optimization implementation; both must
produce identical id assignments, including chained merges, invalid
geometries, duplicate index labels, string ids and a missing id column.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from rtree import index
from shapely.errors import GEOSException
from shapely.geometry import Polygon

from voxcity.geoprocessor.overlap import process_building_footprints_by_overlap


def _legacy_overlap(filtered_gdf, overlap_threshold=0.5):
    """
    Merge overlapping buildings based on area overlap ratio, assigning the ID of the larger building
    to smaller overlapping ones.
    """
    gdf = filtered_gdf.copy()

    if 'id' not in gdf.columns:
        gdf['id'] = gdf.index

    if gdf.crs is None:
        gdf_projected = gdf.copy()
    else:
        gdf_projected = gdf.to_crs("EPSG:3857")

    gdf_projected['area'] = gdf_projected.geometry.area
    gdf_projected = gdf_projected.sort_values(by='area', ascending=False)
    gdf_projected = gdf_projected.reset_index(drop=True)

    spatial_idx = index.Index()
    for i, geom in enumerate(gdf_projected.geometry):
        if geom.is_valid:
            spatial_idx.insert(i, geom.bounds)
        else:
            fixed_geom = geom.buffer(0)
            if fixed_geom.is_valid:
                spatial_idx.insert(i, fixed_geom.bounds)

    id_mapping = {}

    for i in range(1, len(gdf_projected)):
        current_poly = gdf_projected.iloc[i].geometry
        current_area = gdf_projected.iloc[i].area
        current_id = gdf_projected.iloc[i]['id']

        if current_id in id_mapping:
            continue

        if not current_poly.is_valid:
            current_poly = current_poly.buffer(0)
            if not current_poly.is_valid:
                continue

        potential_overlaps = [j for j in spatial_idx.intersection(current_poly.bounds) if j < i]

        for j in potential_overlaps:
            larger_poly = gdf_projected.iloc[j].geometry
            larger_id = gdf_projected.iloc[j]['id']

            if larger_id in id_mapping:
                larger_id = id_mapping[larger_id]

            if not larger_poly.is_valid:
                larger_poly = larger_poly.buffer(0)
                if not larger_poly.is_valid:
                    continue

            try:
                if current_poly.intersects(larger_poly):
                    overlap = current_poly.intersection(larger_poly)
                    overlap_ratio = overlap.area / current_area
                    if overlap_ratio > overlap_threshold:
                        id_mapping[current_id] = larger_id
                        gdf_projected.at[i, 'id'] = larger_id
                        break
            except (GEOSException, ValueError):
                continue

    for i, row in filtered_gdf.iterrows():
        orig_id = row.get('id')
        if orig_id in id_mapping:
            filtered_gdf.at[i, 'id'] = id_mapping[orig_id]

    return filtered_gdf


def _scene(n, seed, crs="EPSG:4326", invalid_every=0):
    rng = np.random.default_rng(seed)
    polys = []
    for k in range(n):
        x, y = rng.uniform(0, 0.002, 2)
        w, h = rng.uniform(0.00002, 0.0004, 2)
        if invalid_every and k % invalid_every == 0:
            # bow-tie: invalid, repaired by buffer(0)
            polys.append(Polygon([(x, y), (x + w, y + h), (x + w, y), (x, y + h)]))
        else:
            polys.append(Polygon([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]))
    return gpd.GeoDataFrame({"height": rng.uniform(3, 50, n)}, geometry=polys, crs=crs)


def _same(a, b):
    assert list(a.index) == list(b.index)
    assert a.columns.tolist() == b.columns.tolist()
    pd.testing.assert_series_equal(a["id"], b["id"])


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("threshold", [0.2, 0.5, 0.8])
def test_matches_legacy_on_dense_random_scenes(seed, threshold):
    g = _scene(250, seed, invalid_every=17 if seed % 2 else 0)
    g["id"] = np.arange(len(g)) + 100
    new = process_building_footprints_by_overlap(g.copy(), overlap_threshold=threshold)
    old = _legacy_overlap(g.copy(), overlap_threshold=threshold)
    _same(new, old)


def test_some_ids_are_actually_merged():
    g = _scene(250, 0)
    g["id"] = np.arange(len(g))
    out = process_building_footprints_by_overlap(g.copy(), overlap_threshold=0.5)
    assert (out["id"].to_numpy() != np.arange(len(g))).any()


def test_string_ids_duplicate_index_and_no_crs():
    g = _scene(120, 3, crs=None)
    g["id"] = [f"b{k % 90}" for k in range(len(g))]
    g.index = [k % 50 for k in range(len(g))]
    _same(process_building_footprints_by_overlap(g.copy()), _legacy_overlap(g.copy()))


def test_missing_id_column_uses_index_and_leaves_input_without_id():
    g = _scene(120, 4)
    new_in, old_in = g.copy(), g.copy()
    new = process_building_footprints_by_overlap(new_in)
    old = _legacy_overlap(old_in)
    assert new.columns.tolist() == old.columns.tolist()
    assert "id" not in new.columns


def test_zero_area_invalid_footprint_keeps_legacy_semantics():
    # A symmetric bow-tie has raw GEOS area 0; legacy divided an np.float64
    # by it (inf, merged) instead of raising. The optimized path must too.
    g = _scene(150, 1, invalid_every=17)
    g["id"] = np.arange(len(g))
    with np.errstate(divide="ignore", invalid="ignore"):
        _same(process_building_footprints_by_overlap(g.copy()), _legacy_overlap(g.copy()))


@pytest.mark.parametrize("ids", [
    pd.array(range(120), dtype="Int64"),
    pd.Categorical([f"c{k % 70}" for k in range(120)]),
    np.arange(120, dtype=float),
])
def test_extension_and_float_ids_match_legacy(ids):
    g = _scene(120, 6)
    g["id"] = ids
    _same(process_building_footprints_by_overlap(g.copy()), _legacy_overlap(g.copy()))


def test_row_scalars_match_iloc_rows():
    from voxcity.geoprocessor.overlap import _row_scalars
    g = _scene(3, 0)
    for col in [np.arange(3), np.arange(3.0), pd.array([1, None, 3], dtype="Int64"),
                ["a", "b", "c"], [1, "b", 2.5]]:
        g["id"] = col
        assert repr(_row_scalars(g["id"])) == repr([g.iloc[k]["id"] for k in range(3)])


def test_input_is_mutated_in_place_like_before():
    g = _scene(200, 5)
    g["id"] = np.arange(len(g))
    a = g.copy()
    out = process_building_footprints_by_overlap(a)
    assert out is a
