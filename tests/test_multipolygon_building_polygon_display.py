"""V103 (ADR 0103): polygon drawing map displays MultiPolygon building footprints."""
import geopandas as gpd
from shapely.geometry import MultiPolygon, Point, box

from voxcity.geoprocessor.draw.polygon import (
    _footprint_parts,
    display_buildings_and_draw_polygon,
)


PART_A = box(139.7710, 35.6470, 139.7718, 35.6478)
PART_B = box(139.7720, 35.6470, 139.7728, 35.6478)
PLAIN = box(139.7710, 35.6470, 139.7714, 35.6474)
RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]


def _building_layers(map_obj):
    return [
        layer for layer in map_obj.layers
        if getattr(layer, "locations", None) is not None
    ]


def test_footprint_parts_include_multipolygon_members():
    parts = _footprint_parts(MultiPolygon([PART_A, PART_B]))
    assert len(parts) == 2
    assert all(part.geom_type == "Polygon" for part in parts)


def test_footprint_parts_keep_plain_polygon():
    parts = _footprint_parts(PLAIN)
    assert len(parts) == 1
    assert parts[0].equals(PLAIN)


def test_footprint_parts_skip_non_footprint_geometry():
    assert _footprint_parts(Point(139.7714, 35.6474)) == []
    assert _footprint_parts(None) == []


def test_display_draws_multipolygon_building_parts():
    gdf = gpd.GeoDataFrame({
        "id": [1, 42],
        "height": [10.0, 15.0],
        "geometry": [PLAIN, MultiPolygon([PART_A, PART_B])],
    }, crs="EPSG:4326")
    map_obj, drawn = display_buildings_and_draw_polygon(
        building_gdf=gdf, rectangle_vertices=RECT)
    assert drawn == []
    assert len(_building_layers(map_obj)) == 3


def test_display_still_draws_plain_polygon_buildings():
    gdf = gpd.GeoDataFrame({
        "id": [1],
        "height": [10.0],
        "geometry": [PLAIN],
    }, crs="EPSG:4326")
    map_obj, _drawn = display_buildings_and_draw_polygon(
        building_gdf=gdf, rectangle_vertices=RECT)
    assert len(_building_layers(map_obj)) == 1
