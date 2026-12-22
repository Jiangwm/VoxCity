"""V135 (ADR 0135): drawn-polygon vertex extraction requires vertices."""
import pytest

from voxcity.geoprocessor.draw.polygon import get_polygon_vertices


DRAWN = [{"id": 1, "vertices": [(0, 0), (1, 1)]}]


def test_missing_vertices_raises_value_error():
    with pytest.raises(ValueError, match="vertices"):
        get_polygon_vertices([{"id": 1}])


def test_none_polygon_raises_value_error():
    with pytest.raises(ValueError, match="vertices"):
        get_polygon_vertices([None])


def test_missing_id_lookup_raises_value_error():
    with pytest.raises(ValueError, match="id"):
        get_polygon_vertices([{"vertices": [(0, 0)]}], polygon_id=1)


def test_valid_polygons_still_return_vertices():
    assert get_polygon_vertices(DRAWN) == [[(0, 0), (1, 1)]]
    assert get_polygon_vertices(DRAWN, polygon_id=1) == [(0, 0), (1, 1)]


def test_empty_and_none_inputs_still_return_empty():
    assert get_polygon_vertices([]) == []
    assert get_polygon_vertices(None) == []


def test_unknown_id_still_returns_empty():
    assert get_polygon_vertices(DRAWN, polygon_id=99) == []
