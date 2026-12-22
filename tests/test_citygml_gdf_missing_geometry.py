"""V109 (ADR 0109): CityGML tables without a geometry column raise ValueError."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

import voxcity.generator.api as api
from voxcity.geoprocessor.raster.core import compute_grid_shape


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
MESH = 50.0
POLY = box(139.7710, 35.6470, 139.7730, 35.6490)


def _buildings():
    return gpd.GeoDataFrame(
        {"id": [1], "height": [10.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def _terrain():
    return gpd.GeoDataFrame(
        {"elevation": [3.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def _vegetation():
    return gpd.GeoDataFrame(
        {"height": [8.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def _stub(monkeypatch, building_gdf, terrain_gdf, vegetation_gdf):
    shape = compute_grid_shape(RECT, MESH)
    monkeypatch.setattr(
        api, "load_buid_dem_veg_from_citygml",
        lambda **kwargs: (building_gdf, terrain_gdf, vegetation_gdf),
    )
    monkeypatch.setattr(
        api, "get_land_cover_grid", lambda *a, **k: np.zeros(shape, dtype=int))


def _generate():
    return api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", MESH,
        citygml_path="/tmp/fake.gml",
        save_voxcity_data=False,
        quiet=True,
        gridvis=False,
        print_class_info=False,
        detect_ocean=False,
        mask_canopy_under_buildings=False,
    )


def test_citygml_building_missing_geometry_raises_value_error(monkeypatch):
    _stub(monkeypatch, gpd.GeoDataFrame({"height": [10.0]}), _terrain(), None)
    with pytest.raises(ValueError, match="geometry"):
        _generate()


def test_citygml_terrain_missing_geometry_raises_value_error(monkeypatch):
    _stub(monkeypatch, _buildings(), gpd.GeoDataFrame({"elevation": [3.0]}), None)
    with pytest.raises(ValueError, match="geometry"):
        _generate()


def test_citygml_vegetation_missing_geometry_raises_value_error(monkeypatch):
    _stub(monkeypatch, _buildings(), _terrain(), gpd.GeoDataFrame({"height": [8.0]}))
    with pytest.raises(ValueError, match="geometry"):
        _generate()


def test_citygml_inactive_geometry_still_builds(monkeypatch):
    buildings = gpd.GeoDataFrame({"id": [1], "height": [10.0], "geometry": [POLY]})
    _stub(monkeypatch, buildings, _terrain(), _vegetation())
    city = _generate()
    assert float(np.max(city.buildings.heights)) == 10.0
    assert float(np.max(city.dem.elevation)) == 3.0
    assert float(np.max(city.tree_canopy.top)) == 8.0


def test_citygml_tables_with_geometry_still_build(monkeypatch):
    _stub(monkeypatch, _buildings(), _terrain(), _vegetation())
    city = _generate()
    assert float(np.max(city.buildings.heights)) == 10.0
    assert float(np.max(city.dem.elevation)) == 3.0
    assert float(np.max(city.tree_canopy.top)) == 8.0
