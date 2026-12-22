"""
Utilities for processing overlaps between building footprints.
"""

from typing import TYPE_CHECKING, Any, Dict, List

from rtree import index
from pandas.api.types import is_extension_array_dtype
from shapely.errors import GEOSException

if TYPE_CHECKING:
    import geopandas as gpd
    import pandas as pd


def _row_scalars(series: "pd.Series") -> List[Any]:
    """Return a column's values as the scalars a row lookup would yield.

    df.iloc[k][col] on a mixed-dtype frame returns numpy scalars for numpy
    columns and the extension array's scalars (e.g. pd.NA) otherwise.
    """
    if is_extension_array_dtype(series.dtype):
        return list(series.array)
    return list(series.to_numpy())


def _require_building_geometry(gdf):
    """Return *gdf* with an active geometry column, or raise ValueError.

    Building rasterization already rejects a table without geometry.
    Overlap merging used to fail later with a GeoPandas AttributeError
    (ADR 0116).
    """
    if gdf is None:
        raise ValueError("Building GeoDataFrame must have a geometry column.")
    try:
        _ = gdf.geometry
        return gdf
    except AttributeError:
        if hasattr(gdf, "columns") and "geometry" in gdf.columns and hasattr(gdf, "set_geometry"):
            return gdf.set_geometry("geometry")
        raise ValueError("Building GeoDataFrame must have a geometry column.")


def process_building_footprints_by_overlap(
    filtered_gdf: "gpd.GeoDataFrame", overlap_threshold: float = 0.5
) -> "gpd.GeoDataFrame":
    """
    Merge overlapping buildings based on area overlap ratio, assigning the ID of the larger building
    to smaller overlapping ones.
    """
    filtered_gdf = _require_building_geometry(filtered_gdf)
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

    # Pre-extracted columns instead of per-row gdf_projected.iloc[k] access:
    # building a row Series per lookup dominated the runtime. _row_scalars
    # yields the same scalar objects (numpy scalars, pd.NA, ...) as iloc rows,
    # which matters e.g. for np.float64 division by a zero area.
    geoms = list(gdf_projected.geometry)
    areas = _row_scalars(gdf_projected['area'])
    ids = _row_scalars(gdf_projected['id'])

    id_mapping: Dict[Any, Any] = {}

    for i in range(1, len(gdf_projected)):
        current_poly = geoms[i]
        current_area = areas[i]
        current_id = ids[i]

        if current_id in id_mapping:
            continue

        if not current_poly.is_valid:
            current_poly = current_poly.buffer(0)
            if not current_poly.is_valid:
                continue

        potential_overlaps = [j for j in spatial_idx.intersection(current_poly.bounds) if j < i]

        for j in potential_overlaps:
            larger_poly = geoms[j]
            larger_id = ids[j]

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
                        # Mirrors the legacy gdf_projected.at[i, 'id'] write,
                        # which later iterations read back via iloc[j]['id'].
                        ids[i] = larger_id
                        break
            except (GEOSException, ValueError):
                continue

    if id_mapping:
        orig_ids = (_row_scalars(filtered_gdf['id']) if 'id' in filtered_gdf.columns
                    else [None] * len(filtered_gdf))
        for label, orig_id in zip(filtered_gdf.index, orig_ids):
            if orig_id in id_mapping:
                filtered_gdf.at[label, 'id'] = id_mapping[orig_id]

    return filtered_gdf
