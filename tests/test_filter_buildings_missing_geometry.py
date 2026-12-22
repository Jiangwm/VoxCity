"""V129 (ADR 0129): building GeoJSON filtering requires a geometry."""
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


def test_missing_geometry_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        filter_buildings([{"type": "Feature", "properties": {"id": 1}}], PLOT)


def test_none_geometry_raises_value_error():
    feature = dict(FEATURE)
    feature["geometry"] = None
    with pytest.raises(ValueError, match="geometry"):
        filter_buildings([feature], PLOT)


def test_none_input_raises_value_error():
    with pytest.raises(ValueError, match="GeoJSON"):
        filter_buildings(None, PLOT)


def test_valid_feature_still_filters():
    result = filter_buildings([FEATURE], PLOT)
    assert len(result) == 1
    assert result[0]["properties"]["id"] == 1


def test_empty_list_still_returns_no_features():
    assert filter_buildings([], PLOT) == []


def test_invalid_polygon_is_still_skipped():
    invalid = {
        "type": "Feature",
        "properties": {"id": 1},
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0]]]},
    }
    assert filter_buildings([invalid], PLOT) == []
