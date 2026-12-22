"""V114 (ADR 0114): land-cover editor and building GeoJSON require geometry."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.draw.edit_landcover import edit_landcover
from voxcity.geoprocessor.geojson import build_building_geojson


BUILDING = box(139.7710, 35.6470, 139.7730, 35.6490)
RECT = [
    (139.770, 35.646), (139.770, 35.650),
    (139.775, 35.650), (139.775, 35.646),
]


class _LandCover:
    def __init__(self):
        self.classes = np.zeros((4, 4), dtype=int)

        class _Meta:
            meshsize = 1.0

        self.meta = _Meta()


class _City:
    def __init__(self, extras):
        self.extras = extras
        self.tree_canopy = None
        self.land_cover = _LandCover()


def _city(building_gdf):
    extras = {
        "rectangle_vertices": RECT,
        "land_cover_source": "OpenStreetMap",
    }
    if building_gdf is not None:
        extras["building_gdf"] = building_gdf
    return _City(extras)


def test_landcover_editor_missing_building_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [10.0]})
    with pytest.raises(ValueError, match="geometry"):
        edit_landcover(_city(gdf), initial_center=(139.772, 35.648))


def test_building_geojson_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [10.0]})
    with pytest.raises(ValueError, match="geometry"):
        build_building_geojson(gdf)


def test_inactive_building_geometry_still_opens_landcover_editor():
    gdf = gpd.GeoDataFrame({"id": [1], "geometry": [BUILDING]})
    _map, classes = edit_landcover(
        _city(gdf), initial_center=(139.772, 35.648))
    assert classes.shape == (4, 4)
    fc = build_building_geojson(gdf)
    assert len(fc["features"]) == 1


def test_geometry_table_still_opens_landcover_editor():
    gdf = gpd.GeoDataFrame(
        {"id": [1], "geometry": [BUILDING]},
        geometry="geometry",
        crs="EPSG:4326",
    )
    _map, classes = edit_landcover(
        _city(gdf), initial_center=(139.772, 35.648))
    assert classes.shape == (4, 4)


def test_none_building_table_still_opens_landcover_editor():
    _map, classes = edit_landcover(
        _city(None), initial_center=(139.772, 35.648))
    assert classes.shape == (4, 4)
    assert build_building_geojson(None)["features"] == []
