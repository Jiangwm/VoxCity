"""V79 (ADR 0079): CityGML complementary downloads honor output_dir."""
import geopandas as gpd
import numpy as np
from shapely.geometry import box

import voxcity.generator.api as api


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _buildings():
    return gpd.GeoDataFrame(
        {"height": [20.0], "min_height": [0.0], "id": [1]},
        geometry=[box(139.7715, 35.6475, 139.772, 35.648)],
        crs="EPSG:4326",
    )


def _empty_buildings():
    return gpd.GeoDataFrame(
        columns=["id", "height", "geometry"],
        geometry="geometry",
        crs="EPSG:4326",
    )


def _stub_citygml(monkeypatch):
    shape = (9, 9)
    buildings = _buildings()
    monkeypatch.setattr(
        api, "load_buid_dem_veg_from_citygml",
        lambda **kwargs: (buildings, None, None),
    )
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), buildings),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_mbfp_complement_uses_requested_output_dir(monkeypatch, tmp_path):
    _stub_citygml(monkeypatch)
    seen = {}

    def fake_mbfp(output_dir, rectangle_vertices, quiet=False, **kwargs):
        seen["output_dir"] = output_dir
        return _empty_buildings()

    monkeypatch.setattr(api, "get_mbfp_gdf", fake_mbfp)
    requested = str(tmp_path / "citygml-out")
    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 50.0, citygml_path="unused.gml",
        output_dir=requested,
        building_complementary_source="Microsoft Building Footprints",
        gridvis=False, save_voxcity_data=False, dem_source="Flat", quiet=True)
    assert seen["output_dir"] == requested


def test_citygml_eubucco_complement_uses_requested_output_dir(monkeypatch, tmp_path):
    _stub_citygml(monkeypatch)
    seen = {}

    def fake_eubucco(rectangle_vertices, output_dir, **kwargs):
        seen["output_dir"] = output_dir
        return _empty_buildings()

    monkeypatch.setattr(api, "load_gdf_from_eubucco", fake_eubucco)
    requested = str(tmp_path / "citygml-eubucco")
    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 50.0, citygml_path="unused.gml",
        output_dir=requested,
        building_complementary_source="EUBUCCO v0.1",
        gridvis=False, save_voxcity_data=False, dem_source="Flat", quiet=True)
    assert seen["output_dir"] == requested
