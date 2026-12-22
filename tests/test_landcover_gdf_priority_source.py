"""V58 (ADR 0058): GDF land-cover rasterization rejects sources without priorities."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.raster.landcover import create_land_cover_grid_from_gdf_polygon

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def _gdf():
    return gpd.GeoDataFrame(
        {"class": ["Building"]},
        geometry=[box(139.771, 35.647, 139.773, 35.649)],
        crs="EPSG:4326",
    )


def test_gdf_rasterizer_unsupported_source_raises_value_error():
    with pytest.raises(ValueError, match="No land cover class priority"):
        create_land_cover_grid_from_gdf_polygon(
            _gdf(), 50.0, "Urbanwatch", RECT, detect_ocean=False)


def test_gdf_rasterizer_osm_still_works():
    grid = create_land_cover_grid_from_gdf_polygon(
        _gdf(), 50.0, "OpenStreetMap", RECT, detect_ocean=False)
    assert "Building" in set(grid.ravel())
