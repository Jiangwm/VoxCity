"""V138 (ADR 0138): GeoPackage loading requires a path."""
import geopandas as gpd
import pytest
from pyogrio.errors import DataSourceError
from shapely.geometry import Polygon

from voxcity.geoprocessor.io import get_gdf_from_gpkg


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _write_gpkg(path):
    gdf = gpd.GeoDataFrame(
        {"name": ["A"]},
        geometry=[Polygon([(139.771, 35.647), (139.772, 35.647),
                           (139.772, 35.648), (139.771, 35.647)])],
        crs="EPSG:4326",
    )
    gdf.to_file(path, driver="GPKG")


def test_none_path_raises_value_error():
    with pytest.raises(ValueError, match="GeoPackage path"):
        get_gdf_from_gpkg(None, RECT, quiet=True)


def test_missing_file_still_raises_data_source_error():
    with pytest.raises(DataSourceError):
        get_gdf_from_gpkg("/tmp/does-not-exist-v138.gpkg", RECT, quiet=True)


def test_valid_gpkg_still_loads(tmp_path):
    path = tmp_path / "buildings.gpkg"
    _write_gpkg(path)
    result = get_gdf_from_gpkg(str(path), RECT, quiet=True)
    assert len(result) == 1
    assert result.crs.to_epsg() == 4326
    assert "id" in result.columns


def test_none_rectangle_still_loads(tmp_path):
    path = tmp_path / "buildings.gpkg"
    _write_gpkg(path)
    result = get_gdf_from_gpkg(str(path), None, quiet=True)
    assert len(result) == 1
