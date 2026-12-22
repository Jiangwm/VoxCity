"""V61 (ADR 0061): unknown building sources raise ValueError, not UnboundLocalError."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

import voxcity.generator.api as api
import voxcity.generator.grids as grids

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _gdf():
    return gpd.GeoDataFrame(
        {"height": [10.0], "id": [1]},
        geometry=[box(139.771, 35.647, 139.773, 35.649)],
        crs="EPSG:4326",
    )


def test_unknown_building_source_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="Unknown building_source"):
        grids.get_building_height_grid(
            RECT, 50.0, "NotARealSource", str(tmp_path),
            gridvis=False, quiet=True)


def test_local_file_non_gpkg_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="Unsupported building file format"):
        grids.get_building_height_grid(
            RECT, 50.0, "Local file", str(tmp_path),
            building_path=str(tmp_path / "foo.shp"),
            gridvis=False, quiet=True)


def test_unknown_complementary_source_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="Unknown building_complementary_source"):
        grids.get_building_height_grid(
            RECT, 50.0, "GeoDataFrame", str(tmp_path), building_gdf=_gdf(),
            building_complementary_source="NotARealSource",
            gridvis=False, quiet=True)


def test_provided_gdf_osm_complement_uses_floor_height(tmp_path, monkeypatch):
    captured = {}

    def fake_osm(rectangle_vertices, floor_height=3.0, **kwargs):
        captured["floor_height"] = floor_height
        return _gdf().iloc[0:0]

    monkeypatch.setattr(grids, "load_gdf_from_openstreetmap", fake_osm)
    grids.get_building_height_grid(
        RECT, 50.0, "GeoDataFrame", str(tmp_path), building_gdf=_gdf(),
        building_complementary_source="OpenStreetMap",
        floor_height=4.5, gridvis=False, quiet=True)
    assert captured["floor_height"] == 4.5


def _stub_citygml_run(monkeypatch):
    shape = (4, 4)
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (_gdf(), None, None))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    heights = np.zeros(shape)
    heights[1, 1] = 20.0
    bmin = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        bmin[index] = []
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (heights, bmin, np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_unknown_complementary_source_raises(monkeypatch):
    _stub_citygml_run(monkeypatch)
    with pytest.raises(ValueError, match="Unknown building_complementary_source"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat",
            building_complementary_source="NotARealSource")
