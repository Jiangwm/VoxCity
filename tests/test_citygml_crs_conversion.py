"""V48 (ADR 0048): CityGML CRS conversion failures must not be swallowed."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

import voxcity.generator.api as api
from voxcity.geoprocessor.selection import find_building_containing_point

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml_run(monkeypatch, building_gdf, terrain_gdf=None, vegetation_gdf=None):
    shape = (4, 4)
    monkeypatch.setattr(
        api, "load_buid_dem_veg_from_citygml",
        lambda **kwargs: (building_gdf, terrain_gdf, vegetation_gdf),
    )
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda gdf, *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                              np.zeros(shape, dtype=int), gdf),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))
    monkeypatch.setattr(api, "create_vegetation_height_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def _tokyo_buildings(crs):
    return gpd.GeoDataFrame(
        {"height": [20.0], "min_height": [0.0], "id": [1]},
        geometry=[box(139.771, 35.647, 139.772, 35.648)],
        crs=crs,
    )


def test_citygml_buildings_in_loader_crs_are_stored_as_epsg4326(monkeypatch):
    """The CityGML loader labels footprints EPSG:6697. After a successful
    conversion, extras['building_gdf'] must be EPSG:4326 so landmark lookup
    can compare lon/lat points against the footprints."""
    _stub_citygml_run(monkeypatch, _tokyo_buildings("EPSG:6697"))

    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat")

    stored = city.extras["building_gdf"]
    assert stored.crs.to_epsg() == 4326
    assert find_building_containing_point(stored, (139.7715, 35.6475)) == [1]


def test_citygml_crs_conversion_failure_is_raised(monkeypatch):
    """A failed to_crs used to be swallowed, leaving extras in EPSG:6697.
    Projected-metre footprints then miss every lon/lat landmark query."""
    projected = gpd.GeoDataFrame(
        {"height": [20.0], "min_height": [0.0], "id": [1]},
        geometry=[box(-8000, -35000, -7900, -34900)],
        crs="EPSG:6697",
    )
    _stub_citygml_run(monkeypatch, projected)

    def boom(self, *a, **k):
        raise RuntimeError("forced CRS conversion failure")

    monkeypatch.setattr(gpd.GeoDataFrame, "to_crs", boom)

    with pytest.raises(RuntimeError, match="forced CRS conversion failure"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat")


def test_citygml_complementary_crs_conversion_failure_is_raised(monkeypatch):
    _stub_citygml_run(monkeypatch, None)
    complementary = gpd.GeoDataFrame(
        {"height": [12.0], "min_height": [0.0], "id": [2]},
        geometry=[box(139.771, 35.647, 139.772, 35.648)],
        crs="EPSG:3857",
    )
    monkeypatch.setattr(api, "get_gdf_from_gpkg",
                        lambda *a, **k: complementary)

    def boom(self, *a, **k):
        raise RuntimeError("forced complementary CRS conversion failure")

    monkeypatch.setattr(gpd.GeoDataFrame, "to_crs", boom)

    with pytest.raises(RuntimeError, match="forced complementary CRS conversion failure"):
        api.get_voxcity_CityGML(
            RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
            gridvis=False, save_voxcity_data=False, dem_source="Flat",
            building_complementary_source="Local file",
            building_complementary_path="unused.gpkg")


def test_citygml_missing_crs_is_labelled_epsg4326(monkeypatch):
    gdf = _tokyo_buildings("EPSG:4326").set_crs(None, allow_override=True)
    _stub_citygml_run(monkeypatch, gdf)

    city = api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=False, dem_source="Flat")

    assert city.extras["building_gdf"].crs.to_epsg() == 4326
