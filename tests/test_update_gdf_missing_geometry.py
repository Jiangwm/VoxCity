"""V108 (ADR 0108): update_voxcity requires a geometry column on GDF inputs."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from tests.conftest import make_city
from voxcity.generator.update import update_voxcity
from voxcity.geoprocessor.raster.core import compute_grid_shape


RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]
MESH = 50.0
POLY = box(139.7710, 35.6470, 139.7730, 35.6490)


def _city():
    rows, cols = compute_grid_shape(RECT, MESH)
    return make_city(
        shape=(rows, cols, 6),
        meshsize=MESH,
        extras={"rectangle_vertices": RECT},
    )


def test_building_gdf_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [10.0]})
    with pytest.raises(ValueError, match="geometry"):
        update_voxcity(_city(), building_gdf=gdf)


def test_tree_gdf_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({
        "tree_id": [1],
        "top_height": [8.0],
        "bottom_height": [2.0],
        "crown_diameter": [4.0],
    })
    with pytest.raises(ValueError, match="geometry"):
        update_voxcity(_city(), tree_gdf=gdf)


def test_building_gdf_inactive_geometry_still_updates():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [10.0], "geometry": [POLY]})
    updated = update_voxcity(_city(), building_gdf=gdf)
    assert float(np.max(updated.buildings.heights)) == 10.0


def test_tree_gdf_with_geometry_still_updates():
    gdf = gpd.GeoDataFrame(
        {
            "tree_id": [1],
            "top_height": [8.0],
            "bottom_height": [2.0],
            "crown_diameter": [4.0],
            "geometry": [POLY],
        },
        geometry="geometry",
        crs="EPSG:4326",
    )
    updated = update_voxcity(_city(), tree_gdf=gdf)
    assert float(np.max(updated.tree_canopy.top)) == 8.0
