"""V102 (ADR 0102): building editor area removal includes MultiPolygon footprints."""
import geopandas as gpd
from shapely.geometry import MultiPolygon, Point, Polygon, box

from voxcity.geoprocessor.draw.edit_building import (
    _footprint_hits_removal,
    edit_building,
)
from voxcity.geoprocessor.geojson import build_building_geojson


PART_A = box(139.7710, 35.6470, 139.7718, 35.6478)
PART_B = box(139.7720, 35.6470, 139.7728, 35.6478)
PLAIN = box(139.7710, 35.6470, 139.7714, 35.6474)
REMOVAL = Polygon([
    (139.7705, 35.6465), (139.7730, 35.6465),
    (139.7730, 35.6490), (139.7705, 35.6490),
])


def test_removal_hits_multipolygon_footprint():
    assert _footprint_hits_removal(MultiPolygon([PART_A, PART_B]), REMOVAL)


def test_removal_still_hits_plain_polygon():
    assert _footprint_hits_removal(PLAIN, REMOVAL)


def test_removal_skips_non_footprint_geometry():
    assert not _footprint_hits_removal(Point(139.7714, 35.6474), REMOVAL)
    assert not _footprint_hits_removal(None, REMOVAL)


def test_editor_map_still_draws_multipolygon_buildings():
    gdf = gpd.GeoDataFrame({
        "id": [1, 42],
        "height": [10.0, 15.0],
        "geometry": [PLAIN, MultiPolygon([PART_A, PART_B])],
    }, crs="EPSG:4326")
    fc = build_building_geojson(gdf, include_height=True)
    assert [feature["geometry"]["type"] for feature in fc["features"]] == [
        "Polygon", "MultiPolygon",
    ]
    _map, updated = edit_building(
        building_gdf=gdf, initial_center=(139.772, 35.648))
    hits = [
        int(row["id"])
        for _, row in updated.iterrows()
        if _footprint_hits_removal(row.geometry, REMOVAL)
    ]
    assert hits == [1, 42]
