"""V54 (ADR 0054): CityGML must persist selected_sources before saving."""
import numpy as np

import voxcity.generator.api as api

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml(monkeypatch):
    shape = (4, 4)
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (None, None, None))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_default_save_includes_selected_sources(monkeypatch, tmp_path):
    _stub_citygml(monkeypatch)
    saved = {}

    def fake_save(path, city, quiet=False):
        saved["path"] = path
        saved["extras"] = dict(city.extras)
        saved["quiet"] = quiet

    monkeypatch.setattr(api, "save_voxcity", fake_save)

    save_path = str(tmp_path / "citygml.h5")
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=True, save_path=save_path,
        dem_source="Flat", building_complement_height=15)

    assert saved["path"] == save_path
    selected = saved["extras"]["selected_sources"]
    assert selected["building_source"] == "CityGML"
    assert selected["building_complement_height"] == 15
    assert selected["land_cover_source"] == "OpenStreetMap"
    assert selected["canopy_height_source"] == "Static"
    assert selected["dem_source"] == "Flat"
    assert city.extras["selected_sources"]["building_complement_height"] == 15


def test_citygml_returned_city_has_selected_sources_when_save_disabled(monkeypatch):
    _stub_citygml(monkeypatch)
    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat",
        building_complement_height=12)
    assert city.extras["selected_sources"]["building_complement_height"] == 12
    assert city.extras["selected_sources"]["building_source"] == "CityGML"
