"""V100 (ADR 0100): MultiPolygon footprints can be selected as landmarks."""
import geopandas as gpd
import numpy as np
from shapely.geometry import MultiPolygon, Point, Polygon, box

import voxcity.generator.api as api
import voxcity.generator.pipeline as pipeline
from voxcity.geoprocessor.raster.core import compute_grid_shape
from voxcity.geoprocessor.selection import (
    find_building_containing_point,
    get_buildings_in_drawn_polygon,
)


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
MESH = 50.0
PART1 = box(139.7710, 35.6470, 139.7718, 35.6478)
PART2 = box(139.7720, 35.6470, 139.7728, 35.6478)
DRAWN = [{
    "vertices": [
        (139.7705, 35.6465), (139.7730, 35.6465),
        (139.7730, 35.6490), (139.7705, 35.6490),
    ]
}]


def _multipolygon_gdf():
    return gpd.GeoDataFrame({
        "id": [42],
        "height": [15.0],
        "geometry": [MultiPolygon([PART1, PART2])],
    }, crs="EPSG:4326")


def test_drawn_polygon_selects_multipolygon_building():
    gdf = _multipolygon_gdf()
    assert get_buildings_in_drawn_polygon(gdf, DRAWN, operation="intersect") == [42]
    assert get_buildings_in_drawn_polygon(gdf, DRAWN, operation="within") == [42]


def test_point_inside_either_part_selects_multipolygon_building():
    gdf = _multipolygon_gdf()
    assert find_building_containing_point(gdf, (139.7714, 35.6474)) == [42]
    assert find_building_containing_point(gdf, (139.7724, 35.6474)) == [42]


def test_polygon_lookup_still_selects_plain_footprint():
    gdf = gpd.GeoDataFrame({
        "id": [7],
        "geometry": [Polygon([(139.771, 35.647), (139.7714, 35.647),
                              (139.7714, 35.6474), (139.771, 35.6474)])],
    }, crs="EPSG:4326")
    drawn = [{
        "vertices": [
            (139.7705, 35.6465), (139.772, 35.6465),
            (139.772, 35.648), (139.7705, 35.648),
        ]
    }]
    assert get_buildings_in_drawn_polygon(gdf, drawn, operation="intersect") == [7]
    assert find_building_containing_point(gdf, (139.7712, 35.6472)) == [7]


def test_non_footprint_geometry_is_still_skipped():
    gdf = gpd.GeoDataFrame({
        "id": [3],
        "geometry": [Point(139.7714, 35.6474)],
    }, crs="EPSG:4326")
    assert get_buildings_in_drawn_polygon(gdf, DRAWN, operation="intersect") == []
    assert find_building_containing_point(gdf, (139.7714, 35.6474)) == []


def test_generated_multipolygon_building_is_selectable(monkeypatch):
    shape = compute_grid_shape(RECT, MESH)
    monkeypatch.setattr(
        pipeline, "get_land_cover_grid", lambda *a, **k: np.zeros(shape, dtype=int))
    city = api.get_voxcity(
        RECT, MESH,
        building_source="GeoDataFrame",
        building_gdf=_multipolygon_gdf(),
        building_complementary_source="None",
        land_cover_source="OpenStreetMap",
        canopy_height_source="Static",
        dem_source="Flat",
        save_voxcity_data=False,
        quiet=True,
        gridvis=False,
        print_class_info=False,
        detect_ocean=False,
        parallel_download=False,
    )
    stored = city.extras["building_gdf"]
    assert stored.geometry.iloc[0].geom_type == "MultiPolygon"
    assert 42 in {int(v) for v in city.buildings.ids.ravel()}
    assert get_buildings_in_drawn_polygon(stored, DRAWN, operation="intersect") == [42]
    assert find_building_containing_point(stored, (139.7714, 35.6474)) == [42]
