"""V132 (ADR 0132): landmark point lookup requires a coordinate pair."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.selection import find_building_containing_point


GDF = gpd.GeoDataFrame(
    {"id": [1], "height": [10.0]},
    geometry=[box(0, 0, 1, 1)],
    crs="EPSG:4326",
)


def test_none_point_raises_value_error():
    with pytest.raises(ValueError, match="coordinate pair"):
        find_building_containing_point(GDF, None)


def test_incomplete_point_raises_value_error():
    with pytest.raises(ValueError, match="coordinate pair"):
        find_building_containing_point(GDF, (0.5,))


def test_valid_tuple_still_selects():
    assert find_building_containing_point(GDF, (0.5, 0.5)) == [1]


def test_valid_list_still_selects():
    assert find_building_containing_point(GDF, [0.5, 0.5]) == [1]


def test_outside_point_still_returns_empty():
    assert find_building_containing_point(GDF, (2.0, 2.0)) == []
