"""V111 (ADR 0111): building map and editor require a geometry column."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.draw.edit_building import edit_building
from voxcity.geoprocessor.draw.polygon import display_buildings_and_draw_polygon


POLY = box(139.7710, 35.6470, 139.7730, 35.6490)
RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]


def _building_layers(map_obj):
    return [
        layer for layer in map_obj.layers
        if getattr(layer, "locations", None) is not None
    ]


def test_display_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [42], "height": [15.0]})
    with pytest.raises(ValueError, match="geometry"):
        display_buildings_and_draw_polygon(
            building_gdf=gdf, rectangle_vertices=RECT)


def test_editor_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [42], "height": [15.0]})
    with pytest.raises(ValueError, match="geometry"):
        edit_building(building_gdf=gdf, initial_center=(139.772, 35.648))


def test_inactive_geometry_still_opens_building_map_and_editor():
    gdf = gpd.GeoDataFrame({"id": [42], "geometry": [POLY]})
    map_obj, drawn = display_buildings_and_draw_polygon(
        building_gdf=gdf, rectangle_vertices=RECT)
    assert drawn == []
    assert len(_building_layers(map_obj)) == 1
    _map, updated = edit_building(
        building_gdf=gdf, initial_center=(139.772, 35.648))
    assert list(updated["id"]) == [42]


def test_geometry_table_still_opens_building_map_and_editor():
    gdf = gpd.GeoDataFrame(
        {"id": [42], "geometry": [POLY]}, geometry="geometry", crs="EPSG:4326")
    map_obj, _drawn = display_buildings_and_draw_polygon(
        building_gdf=gdf, rectangle_vertices=RECT)
    assert len(_building_layers(map_obj)) == 1
    _map, updated = edit_building(
        building_gdf=gdf, initial_center=(139.772, 35.648))
    assert list(updated["id"]) == [42]


def test_none_building_table_still_opens_empty_map_and_editor():
    map_obj, drawn = display_buildings_and_draw_polygon(
        building_gdf=None, rectangle_vertices=RECT)
    assert drawn == []
    assert _building_layers(map_obj) == []
    _map, updated = edit_building(
        building_gdf=None, initial_center=(139.772, 35.648))
    assert updated.empty
