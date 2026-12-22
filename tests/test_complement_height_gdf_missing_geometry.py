"""V115 (ADR 0115): complementary height extraction requires geometry."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.heights import (
    complement_building_heights_from_gdf,
    extract_building_heights_from_gdf,
    extract_building_heights_from_geotiff,
)


POLY = box(139.7710, 35.6470, 139.7730, 35.6490)


def _with_geometry(ids, heights):
    return gpd.GeoDataFrame(
        {"id": ids, "height": heights, "geometry": [POLY] * len(ids)},
        geometry="geometry",
        crs="EPSG:4326",
    )


def test_extract_heights_primary_missing_geometry_raises_value_error():
    primary = gpd.GeoDataFrame({"id": [1], "height": [0.0]})
    reference = _with_geometry([2], [12.0])
    with pytest.raises(ValueError, match="geometry"):
        extract_building_heights_from_gdf(primary, reference, quiet=True)


def test_extract_heights_reference_missing_geometry_raises_value_error():
    primary = _with_geometry([1], [0.0])
    reference = gpd.GeoDataFrame({"id": [2], "height": [12.0]})
    with pytest.raises(ValueError, match="geometry"):
        extract_building_heights_from_gdf(primary, reference, quiet=True)


def test_complement_heights_missing_geometry_raises_value_error():
    primary = gpd.GeoDataFrame({"id": [1], "height": [0.0]})
    reference = _with_geometry([2], [12.0])
    with pytest.raises(ValueError, match="geometry"):
        complement_building_heights_from_gdf(primary, reference, quiet=True)


def test_geotiff_heights_missing_geometry_raises_value_error():
    gdf = gpd.GeoDataFrame({"id": [1], "height": [0.0]})
    with pytest.raises(ValueError, match="geometry"):
        extract_building_heights_from_geotiff("/tmp/does-not-exist.tif", gdf, quiet=True)


def test_inactive_geometry_still_fills_missing_height():
    primary = gpd.GeoDataFrame({"id": [1], "height": [0.0], "geometry": [POLY]})
    reference = gpd.GeoDataFrame({"id": [2], "height": [12.0], "geometry": [POLY]})
    result = extract_building_heights_from_gdf(primary, reference, quiet=True)
    assert list(result["height"]) == [12.0]


def test_geometry_tables_still_fill_missing_height():
    primary = _with_geometry([1], [0.0])
    reference = _with_geometry([2], [12.0])
    result = extract_building_heights_from_gdf(primary, reference, quiet=True)
    assert list(result["height"]) == [12.0]


def test_empty_table_without_geometry_raises_value_error():
    primary = gpd.GeoDataFrame({"id": [], "height": []})
    reference = _with_geometry([2], [12.0])
    with pytest.raises(ValueError, match="geometry"):
        extract_building_heights_from_gdf(primary, reference, quiet=True)
