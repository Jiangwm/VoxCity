"""V99 (ADR 0099): GeoPackage building ids are kept when the file already has them."""
import geopandas as gpd
import numpy as np
from shapely.geometry import box

import voxcity.generator.api as api
import voxcity.generator.pipeline as pipeline
from voxcity.geoprocessor.io import get_gdf_from_gpkg
from voxcity.geoprocessor.raster.core import compute_grid_shape
from voxcity.geoprocessor.selection import get_buildings_in_drawn_polygon


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]
MESH = 50.0
DRAWN = [{
    "vertices": [
        (139.7705, 35.6465), (139.772, 35.6465),
        (139.772, 35.648), (139.7705, 35.648),
    ]
}]


def _building_gdf(with_id):
    data = {
        "height": [15.0],
        "geometry": [box(139.771, 35.647, 139.7714, 35.6474)],
    }
    if with_id:
        data["id"] = [42]
    return gpd.GeoDataFrame(data, crs="EPSG:4326")


def test_gpkg_keeps_existing_building_id(tmp_path):
    path = tmp_path / "buildings.gpkg"
    _building_gdf(with_id=True).to_file(path, driver="GPKG")
    loaded = get_gdf_from_gpkg(str(path), RECT, quiet=True)
    assert int(loaded.iloc[0]["id"]) == 42


def test_gpkg_assigns_index_when_id_is_missing(tmp_path):
    path = tmp_path / "buildings.gpkg"
    _building_gdf(with_id=False).to_file(path, driver="GPKG")
    loaded = get_gdf_from_gpkg(str(path), RECT, quiet=True)
    assert "id" in loaded.columns
    assert int(loaded.iloc[0]["id"]) == int(loaded.index[0])


def test_local_file_generation_keeps_gpkg_building_id(monkeypatch, tmp_path):
    path = tmp_path / "buildings.gpkg"
    _building_gdf(with_id=True).to_file(path, driver="GPKG")
    shape = compute_grid_shape(RECT, MESH)
    monkeypatch.setattr(
        pipeline, "get_land_cover_grid", lambda *a, **k: np.zeros(shape, dtype=int))
    city = api.get_voxcity(
        RECT, MESH,
        building_source="Local file",
        building_path=str(path),
        building_complementary_source="None",
        land_cover_source="OpenStreetMap",
        canopy_height_source="Static",
        dem_source="Flat",
        save_voxcity_data=False,
        quiet=True,
        gridvis=False,
        print_class_info=False,
        detect_ocean=False,
        parallel_download=False,
    )
    stored = city.extras["building_gdf"]
    assert int(stored.iloc[0]["id"]) == 42
    assert 42 in {int(v) for v in city.buildings.ids.ravel()}
    assert get_buildings_in_drawn_polygon(stored, DRAWN, operation="intersect") == [42]
