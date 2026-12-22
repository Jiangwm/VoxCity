"""V136 (ADR 0136): building table merge requires an ID column list."""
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


def test_none_id_columns_raises_value_error():
    with pytest.raises(ValueError, match="ID columns"):
        merge_gdfs_with_id_conflict_resolution(_gdf([1]), _gdf([2]), id_columns=None)


def test_default_id_columns_still_merge():
    result = merge_gdfs_with_id_conflict_resolution(_gdf([1]), _gdf([2]))
    assert isinstance(result, gpd.GeoDataFrame)
    assert list(result["id"]) == [1, 2]


def test_custom_id_columns_still_merge():
    result = merge_gdfs_with_id_conflict_resolution(
        _gdf([1]), _gdf([2]), id_columns=["id"]
    )
    assert list(result["id"]) == [1, 2]


def test_empty_id_columns_still_merge_without_resolution():
    result = merge_gdfs_with_id_conflict_resolution(
        _gdf([1]), _gdf([1]), id_columns=[]
    )
    assert len(result) == 2
