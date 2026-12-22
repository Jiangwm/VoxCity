"""V134 (ADR 0134): building GeoJSON filtering requires a plotting box."""
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.selection import filter_buildings


PLOT = box(0, 0, 2, 2)
FEATURE = {
    "type": "Feature",
    "properties": {"id": 1},
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
    },
}


def test_none_plotting_box_raises_value_error():
    with pytest.raises(ValueError, match="Plotting box"):
        filter_buildings([FEATURE], None)


def test_non_geometry_plotting_box_raises_value_error():
    with pytest.raises(ValueError, match="Plotting box"):
        filter_buildings([FEATURE], [(0, 0), (2, 2)])


def test_valid_feature_still_filters():
    result = filter_buildings([FEATURE], PLOT)
    assert len(result) == 1
    assert result[0]["properties"]["id"] == 1


def test_empty_list_still_returns_no_features():
    assert filter_buildings([], PLOT) == []


def test_feature_outside_box_still_excluded():
    outside = {
        "type": "Feature",
        "properties": {"id": 2},
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[10, 10], [11, 10], [11, 11], [10, 11], [10, 10]]],
        },
    }
    assert filter_buildings([outside], PLOT) == []
