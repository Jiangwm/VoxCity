"""V57 (ADR 0057): CityGML extras store the same source keys as the pipeline."""
import numpy as np

import voxcity.generator.api as api
from voxcity.exporter.netcdf import NetCDFExporter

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


def _citygml(monkeypatch):
    _stub_citygml(monkeypatch)
    return api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat")


def test_citygml_extras_include_pipeline_source_keys(monkeypatch):
    city = _citygml(monkeypatch)
    assert city.extras["building_source"] == "CityGML"
    assert city.extras["canopy_height_source"] == "Static"
    assert city.extras["dem_source"] == "Flat"
    assert city.extras["land_cover_source"] == "OpenStreetMap"


def test_citygml_netcdf_export_writes_source_attrs(monkeypatch, tmp_path):
    city = _citygml(monkeypatch)
    path = NetCDFExporter().export(city, str(tmp_path), "city")
    import netCDF4
    with netCDF4.Dataset(path) as ds:
        assert ds.building_source == "CityGML"
        assert ds.dem_source == "Flat"
        assert ds.land_cover_source == "OpenStreetMap"
