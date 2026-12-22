"""V113 (ADR 0113): tree editor requires geometry columns."""
import geopandas as gpd
import pytest
from shapely.geometry import Point, box

from voxcity.geoprocessor.draw.edit_tree import create_tree_editor, edit_tree


TREE = Point(139.7720, 35.6480)
BUILDING = box(139.7710, 35.6470, 139.7730, 35.6490)
RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]


def _tree_gdf(**kwargs):
    data = {
        "tree_id": [1],
        "top_height": [8.0],
        "bottom_height": [0.0],
        "crown_diameter": [4.0],
        "geometry": [TREE],
    }
    data.update(kwargs)
    return gpd.GeoDataFrame(data, geometry="geometry", crs="EPSG:4326")


class _City:
    def __init__(self, extras):
        self.extras = extras
        self.tree_canopy = None
        self.land_cover = None


def test_tree_editor_missing_tree_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({
        "tree_id": [1],
        "top_height": [8.0],
        "bottom_height": [0.0],
        "crown_diameter": [4.0],
    })
    with pytest.raises(ValueError, match="geometry"):
        edit_tree(tree_gdf=gdf, initial_center=(139.772, 35.648))


def test_create_tree_editor_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({
        "tree_id": [1],
        "top_height": [8.0],
        "bottom_height": [0.0],
        "crown_diameter": [4.0],
    })
    with pytest.raises(ValueError, match="geometry"):
        create_tree_editor(gdf, initial_center=(139.772, 35.648))


def test_tree_editor_missing_building_geometry_raises_value_error():
    city = _City({
        "tree_gdf": _tree_gdf(),
        "building_gdf": gpd.GeoDataFrame({"id": [1], "height": [10.0]}),
        "rectangle_vertices": RECT,
    })
    with pytest.raises(ValueError, match="geometry"):
        edit_tree(city, initial_center=(139.772, 35.648))


def test_inactive_geometry_still_opens_tree_editor():
    trees = gpd.GeoDataFrame({
        "tree_id": [1],
        "top_height": [8.0],
        "bottom_height": [0.0],
        "crown_diameter": [4.0],
        "geometry": [TREE],
    })
    buildings = gpd.GeoDataFrame({"id": [1], "geometry": [BUILDING]})
    city = _City({
        "tree_gdf": trees,
        "building_gdf": buildings,
        "rectangle_vertices": RECT,
    })
    _map, updated, _top, _bottom = edit_tree(
        city, initial_center=(139.772, 35.648))
    assert list(updated["tree_id"]) == [1]


def test_geometry_tables_still_open_tree_editor():
    city = _City({
        "tree_gdf": _tree_gdf(),
        "building_gdf": gpd.GeoDataFrame(
            {"id": [1], "geometry": [BUILDING]},
            geometry="geometry",
            crs="EPSG:4326",
        ),
        "rectangle_vertices": RECT,
    })
    _map, updated, _top, _bottom = edit_tree(
        city, initial_center=(139.772, 35.648))
    assert list(updated["tree_id"]) == [1]


def test_none_tree_table_still_opens_empty_editor():
    _map, updated, _top, _bottom = edit_tree(
        tree_gdf=None, initial_center=(139.772, 35.648), rectangle_vertices=RECT)
    assert updated.empty
