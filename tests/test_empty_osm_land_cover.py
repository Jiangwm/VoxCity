"""V72 (ADR 0072): empty OSM land cover keeps a class column."""
import numpy as np

import voxcity.downloader.osm as osm
import voxcity.generator.grids as grids
from voxcity.geoprocessor.raster.landcover import create_land_cover_grid_from_gdf_polygon
from voxcity.utils.lc import get_land_cover_classes, convert_land_cover_array


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def test_empty_osm_land_cover_loader_has_class_column(monkeypatch):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: {"elements": []})
    gdf = osm.load_land_cover_gdf_from_osm(
        RECT, use_download_cache=False, quiet=True)
    assert len(gdf) == 0
    assert "class" in gdf.columns
    assert gdf.crs.to_epsg() == 4326


def test_empty_osm_land_cover_grid_uses_default_class(monkeypatch, tmp_path):
    monkeypatch.setattr(osm, "_fetch_overpass_with_retry",
                        lambda *a, **k: {"elements": []})
    grid = grids.get_land_cover_grid(
        RECT, 50.0, "OpenStreetMap", str(tmp_path),
        gridvis=False, quiet=True, detect_ocean=False,
        use_download_cache=False)
    classes = get_land_cover_classes("OpenStreetMap")
    default_code = convert_land_cover_array(
        np.array([["Developed space"]]), classes)[0, 0]
    assert grid.shape == (9, 9)
    assert np.all(grid == default_code)


def test_empty_gdf_with_class_column_rasterizes_to_default():
    import geopandas as gpd
    empty = gpd.GeoDataFrame(
        columns=["class", "geometry"], geometry="geometry", crs="EPSG:4326")
    grid = create_land_cover_grid_from_gdf_polygon(
        empty, 50.0, "OpenStreetMap", RECT, detect_ocean=False)
    assert grid.shape == (9, 9)
    assert set(np.unique(grid)) == {"Developed space"}
