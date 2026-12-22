"""V116 (ADR 0116): overlap merging requires a building geometry column."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.overlap import process_building_footprints_by_overlap


POLY_A = box(139.7710, 35.6470, 139.7730, 35.6490)
POLY_B = box(139.7715, 35.6475, 139.7735, 35.6495)


def _overlapping_table():
    return gpd.GeoDataFrame(
        {"id": [1, 2], "height": [12.0, 8.0], "geometry": [POLY_A, POLY_B]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def test_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [12.0]})
    with pytest.raises(ValueError, match="geometry"):
        process_building_footprints_by_overlap(gdf)


def test_none_table_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        process_building_footprints_by_overlap(None)


def test_empty_table_without_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [], "height": []})
    with pytest.raises(ValueError, match="geometry"):
        process_building_footprints_by_overlap(gdf)


def test_inactive_geometry_still_merges_overlapping_ids():
    gdf = gpd.GeoDataFrame(
        {"id": [1, 2], "height": [12.0, 8.0], "geometry": [POLY_A, POLY_B]}
    )
    result = process_building_footprints_by_overlap(gdf, overlap_threshold=0.1)
    assert result["id"].nunique() == 1


def test_geometry_table_still_merges_overlapping_ids():
    result = process_building_footprints_by_overlap(
        _overlapping_table(), overlap_threshold=0.1
    )
    assert result["id"].nunique() == 1
