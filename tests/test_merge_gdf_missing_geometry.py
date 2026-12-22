"""V126 (ADR 0126): building table merge requires a geometry column."""
import geopandas as gpd
import pytest
from shapely.geometry import Point

from voxcity.geoprocessor.merge_utils import merge_gdfs_with_id_conflict_resolution


def _gdf(ids):
    return gpd.GeoDataFrame(
        {
            "id": ids,
            "building_id": ids,
            "geometry": [Point(float(i), float(i)) for i in ids],
        },
        geometry="geometry",
        crs="EPSG:4326",
    )


def test_primary_missing_geometry_raises_value_error():
    gdf1 = gpd.GeoDataFrame({"id": [1], "building_id": [1]})
    with pytest.raises(ValueError, match="geometry"):
        merge_gdfs_with_id_conflict_resolution(gdf1, _gdf([2]))


def test_secondary_missing_geometry_raises_value_error():
    gdf2 = gpd.GeoDataFrame({"id": [2], "building_id": [2]})
    with pytest.raises(ValueError, match="geometry"):
        merge_gdfs_with_id_conflict_resolution(_gdf([1]), gdf2)


def test_both_missing_geometry_raises_value_error():
    gdf1 = gpd.GeoDataFrame({"id": [1], "building_id": [1]})
    gdf2 = gpd.GeoDataFrame({"id": [2], "building_id": [2]})
    with pytest.raises(ValueError, match="geometry"):
        merge_gdfs_with_id_conflict_resolution(gdf1, gdf2)


def test_none_table_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        merge_gdfs_with_id_conflict_resolution(None, _gdf([2]))


def test_inactive_geometry_still_merges():
    gdf1 = gpd.GeoDataFrame(
        {"id": [1], "building_id": [1], "geometry": [Point(0, 0)]},
        crs="EPSG:4326",
    )
    gdf2 = gpd.GeoDataFrame(
        {"id": [2], "building_id": [2], "geometry": [Point(1, 1)]},
        crs="EPSG:4326",
    )
    result = merge_gdfs_with_id_conflict_resolution(gdf1, gdf2)
    assert isinstance(result, gpd.GeoDataFrame)
    assert list(result["id"]) == [1, 2]
    assert result.geometry.notna().all()


def test_geometry_tables_still_merge():
    result = merge_gdfs_with_id_conflict_resolution(_gdf([1]), _gdf([2]))
    assert isinstance(result, gpd.GeoDataFrame)
    assert list(result["id"]) == [1, 2]
    assert result.geometry.notna().all()
