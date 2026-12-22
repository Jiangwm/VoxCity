"""V131 (ADR 0131): drawn-polygon building lookup requires vertices."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.selection import get_buildings_in_drawn_polygon


GDF = gpd.GeoDataFrame(
    {"id": [1], "height": [10.0]},
    geometry=[box(0, 0, 1, 1)],
    crs="EPSG:4326",
)
DRAWN = [{"vertices": [(-1, -1), (2, -1), (2, 2), (-1, 2), (-1, -1)]}]


def test_missing_vertices_raises_value_error():
    with pytest.raises(ValueError, match="vertices"):
        get_buildings_in_drawn_polygon(GDF, [{"foo": 1}], operation="intersect")


def test_none_polygon_raises_value_error():
    with pytest.raises(ValueError, match="vertices"):
        get_buildings_in_drawn_polygon(GDF, [None], operation="intersect")


def test_valid_polygon_still_selects():
    assert get_buildings_in_drawn_polygon(GDF, DRAWN, operation="within") == [1]


def test_empty_drawn_polygons_still_returns_empty():
    assert get_buildings_in_drawn_polygon(GDF, [], operation="within") == []


def test_none_drawn_polygons_still_returns_empty():
    assert get_buildings_in_drawn_polygon(GDF, None, operation="within") == []
