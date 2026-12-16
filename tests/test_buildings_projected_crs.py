"""Building footprints in a projected CRS are rasterized, not silently dropped (ADR 0021)."""
import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import box

from voxcity.geoprocessor.raster import create_building_height_grid_from_gdf_polygon

_RECT = [(139.700, 35.680), (139.702, 35.680), (139.702, 35.6818), (139.700, 35.6818)]


def _gdf():
    return gpd.GeoDataFrame(
        {"height": [20.0, 35.0], "min_height": [0.0, 3.0], "id": [1, 2]},
        geometry=[box(139.7005, 35.6805, 139.7012, 35.6812),
                  box(139.7014, 35.6809, 139.7018, 35.6815)],
        crs="EPSG:4326")


@pytest.mark.parametrize("epsg", [3857, 32654, 6677])
@pytest.mark.parametrize("precise", [False, True])
def test_projected_footprints_match_wgs84(epsg, precise):
    ref = create_building_height_grid_from_gdf_polygon(_gdf(), 5.0, _RECT, overlapping_footprint=precise)
    got = create_building_height_grid_from_gdf_polygon(_gdf().to_crs(epsg=epsg), 5.0, _RECT,
                                                      overlapping_footprint=precise)
    assert (ref[0] > 0).sum() > 50
    # Reprojection round-trips coordinates to ~1e-9 deg, far below a 5 m cell.
    np.testing.assert_array_equal(got[0], ref[0])
    np.testing.assert_array_equal(got[2], ref[2])
    assert got[3].crs.to_epsg() == 4326


def test_wgs84_and_crsless_inputs_unchanged():
    g = _gdf()
    ref = create_building_height_grid_from_gdf_polygon(g, 5.0, _RECT)
    nocrs = create_building_height_grid_from_gdf_polygon(g.set_crs(None, allow_override=True), 5.0, _RECT)
    np.testing.assert_array_equal(nocrs[0], ref[0])
    assert g.crs.to_epsg() == 4326  # caller's frame not modified


def test_projected_complement_gdf_is_reprojected():
    base = _gdf().assign(height=[0.0, 0.0])
    comp = _gdf().to_crs(epsg=3857)
    got = create_building_height_grid_from_gdf_polygon(base, 5.0, _RECT, gdf_comp=comp,
                                                      complement_building_footprints=False)
    assert got[0].max() > 0
