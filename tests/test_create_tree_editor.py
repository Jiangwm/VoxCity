"""V112 (ADR 0112): create_tree_editor opens the tree editor."""
import geopandas as gpd
from shapely.geometry import Point

from voxcity.geoprocessor.draw.edit_tree import create_tree_editor, edit_tree


TREE = Point(139.7720, 35.6480)
RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]


def _tree_gdf():
    return gpd.GeoDataFrame(
        {
            "tree_id": [1],
            "top_height": [8.0],
            "bottom_height": [0.0],
            "crown_diameter": [4.0],
            "geometry": [TREE],
        },
        geometry="geometry",
        crs="EPSG:4326",
    )


class _City:
    def __init__(self, extras):
        self.extras = extras
        self.tree_canopy = None
        self.land_cover = None


def test_create_tree_editor_without_trees_returns_empty_table():
    updated = create_tree_editor()
    assert list(updated.columns) == [
        "tree_id", "top_height", "bottom_height", "crown_diameter", "geometry",
    ]
    assert updated.empty


def test_create_tree_editor_keeps_supplied_trees():
    updated = create_tree_editor(
        _tree_gdf(),
        initial_center=(139.772, 35.648),
        rectangle_vertices=RECT,
    )
    assert list(updated["tree_id"]) == [1]
    assert updated.geometry.iloc[0].equals(TREE)


def test_edit_tree_accepts_tree_gdf_without_voxcity():
    _map, updated, canopy_top, canopy_bottom = edit_tree(
        tree_gdf=_tree_gdf(),
        initial_center=(139.772, 35.648),
        rectangle_vertices=RECT,
    )
    assert list(updated["tree_id"]) == [1]
    assert canopy_top is None
    assert canopy_bottom is None


def test_edit_tree_still_reads_trees_from_voxcity():
    city = _City({"tree_gdf": _tree_gdf(), "rectangle_vertices": RECT})
    _map, updated, _top, _bottom = edit_tree(
        city, initial_center=(139.772, 35.648))
    assert list(updated["tree_id"]) == [1]
