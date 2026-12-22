"""V128 (ADR 0128): land-cover GeoJSON polygons require geometry and class."""
import pytest

from voxcity.utils.lc import create_land_cover_polygons


def _feature(**overrides):
    feature = {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
        },
        "properties": {"class": "Tree"},
    }
    feature.update(overrides)
    return feature


def test_missing_class_raises_value_error():
    feature = _feature(properties={})
    with pytest.raises(ValueError, match="class"):
        create_land_cover_polygons([feature])


def test_missing_geometry_raises_value_error():
    feature = _feature()
    del feature["geometry"]
    with pytest.raises(ValueError, match="geometry"):
        create_land_cover_polygons([feature])


def test_none_geometry_raises_value_error():
    with pytest.raises(ValueError, match="geometry"):
        create_land_cover_polygons([_feature(geometry=None)])


def test_none_input_raises_value_error():
    with pytest.raises(ValueError, match="GeoJSON"):
        create_land_cover_polygons(None)


def test_valid_feature_still_builds_polygons():
    polygons, idx = create_land_cover_polygons([_feature()])
    assert len(polygons) == 1
    assert polygons[0][1] == "Tree"
    assert idx is not None


def test_empty_list_still_returns_no_polygons():
    polygons, idx = create_land_cover_polygons([])
    assert polygons == []
    assert idx is not None
