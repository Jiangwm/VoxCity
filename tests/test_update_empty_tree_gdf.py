"""V96 (ADR 0096): update_voxcity replace with an empty tree table clears canopy."""
import geopandas as gpd
import numpy as np

from tests.conftest import make_city
from voxcity.generator.update import update_voxcity
from voxcity.geoprocessor.raster.core import compute_grid_shape
from voxcity.models import CanopyGrid

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
MESH = 50.0


def _empty_trees():
    return gpd.GeoDataFrame(
        {
            "tree_id": [],
            "top_height": [],
            "bottom_height": [],
            "crown_diameter": [],
            "geometry": [],
        },
        geometry="geometry",
        crs="EPSG:4326",
    )


def _city_with_canopy():
    rows, cols = compute_grid_shape(RECT, MESH)
    city = make_city(
        shape=(rows, cols, 6),
        meshsize=MESH,
        extras={"rectangle_vertices": RECT},
    )
    shape = city.buildings.heights.shape
    city.tree_canopy = CanopyGrid(
        top=np.full(shape, 10.0),
        bottom=np.full(shape, 4.0),
        meta=city.buildings.meta,
    )
    return city


def test_replace_with_empty_tree_gdf_clears_canopy():
    city = _city_with_canopy()
    updated = update_voxcity(city, tree_gdf=_empty_trees(), tree_gdf_mode="replace")
    assert float(np.max(updated.tree_canopy.top)) == 0.0
    assert float(np.max(updated.tree_canopy.bottom)) == 0.0
    assert len(updated.extras["tree_gdf"]) == 0


def test_add_with_empty_tree_gdf_keeps_existing_canopy():
    city = _city_with_canopy()
    updated = update_voxcity(city, tree_gdf=_empty_trees(), tree_gdf_mode="add")
    assert float(np.max(updated.tree_canopy.top)) == 10.0
    assert float(np.max(updated.tree_canopy.bottom)) == 4.0
