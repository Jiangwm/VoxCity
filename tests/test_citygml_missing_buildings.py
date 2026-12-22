"""V98 (ADR 0098): CityGML with no buildings yields an empty building grid."""
import geopandas as gpd
import numpy as np
from shapely.geometry import Point, box

import voxcity.generator.api as api
from voxcity.geoprocessor.raster.core import compute_grid_shape


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
MESH = 50.0


def _terrain():
    return gpd.GeoDataFrame(
        {"elevation": [8.0]},
        geometry=[Point(139.7725, 35.648)],
        crs="EPSG:4326",
    )


def _complement_building():
    return gpd.GeoDataFrame(
        {
            "id": [0],
            "height": [15.0],
            "min_height": [0.0],
            "geometry": [box(139.771, 35.647, 139.772, 35.648)],
        },
        crs="EPSG:4326",
    )


def _stub_citygml(monkeypatch, building_gdf):
    shape = compute_grid_shape(RECT, MESH)
    monkeypatch.setattr(
        api, "load_buid_dem_veg_from_citygml",
        lambda **kwargs: (building_gdf, _terrain(), None),
    )
    monkeypatch.setattr(
        api, "get_land_cover_grid", lambda *a, **k: np.zeros(shape, dtype=int))
    return shape


def _generate(**kwargs):
    return api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", MESH,
        citygml_path="/tmp/fake.gml",
        save_voxcity_data=False,
        quiet=True,
        gridvis=False,
        print_class_info=False,
        detect_ocean=False,
        **kwargs,
    )


def test_citygml_missing_buildings_builds_empty_grid(monkeypatch):
    shape = _stub_citygml(monkeypatch, None)
    city = _generate()
    assert city.buildings.heights.shape == shape
    assert float(np.max(city.buildings.heights)) == 0.0
    stored = city.extras["building_gdf"]
    assert stored is not None
    assert len(stored) == 0
    assert "geometry" in stored.columns


def test_citygml_missing_buildings_still_uses_complement(monkeypatch):
    shape = _stub_citygml(monkeypatch, None)
    monkeypatch.setattr(
        api, "load_gdf_from_openstreetmap",
        lambda *a, **k: _complement_building(),
    )
    city = _generate(
        building_complementary_source="OpenStreetMap",
        complement_building_footprints=True,
        use_download_cache=False,
    )
    assert city.buildings.heights.shape == shape
    assert float(np.max(city.buildings.heights)) == 15.0
