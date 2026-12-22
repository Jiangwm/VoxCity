"""
I/O helpers for reading/writing vector data (GPKG, gzipped GeoJSON lines).
"""

import gzip
import json

import geopandas as gpd
from ..utils.logging import get_logger

_logger = get_logger(__name__)

def get_gdf_from_gpkg(gpkg_path, rectangle_vertices, quiet=False):
    """
    Read a GeoPackage file and convert it to a GeoDataFrame with consistent CRS.

    Note: rectangle_vertices is currently unused but kept for signature compatibility.

    quiet: if True, skip the opening-file progress log. Defaults to False.
    """
    # Complementary GeoTIFF extraction already raises ValueError when a
    # required path is missing. This loader used to fail later with
    # DataSourceError (ADR 0138).
    if gpkg_path is None:
        raise ValueError("GeoPackage path must be a path.")
    if not quiet:
        _logger.info("Opening GPKG file: %s", gpkg_path)
    gdf = gpd.read_file(gpkg_path)

    if gdf.crs is None:
        gdf.set_crs(epsg=4326, inplace=True)
    elif gdf.crs != "EPSG:4326":
        gdf = gdf.to_crs(epsg=4326)

    # Landmark lookup and the building id grid read this column. Overwriting a
    # GeoPackage id with the row index made Local file models disagree with the
    # same footprints passed as a GeoDataFrame (ADR 0099).
    if "id" not in gdf.columns:
        gdf["id"] = gdf.index
    return gdf


def load_gdf_from_multiple_gz(file_paths):
    """
    Load GeoJSON features from multiple gzipped files into a single GeoDataFrame.
    Each line in each file must be a single GeoJSON Feature.
    """
    geojson_objects = []

    # GeoJSON conversion already raises ValueError when the feature list
    # is missing. This loader used to fail later with TypeError (ADR 0133).
    if file_paths is None:
        raise ValueError("Gzipped GeoJSON file paths must be a list.")

    for gz_file_path in file_paths:
        if gz_file_path is None:
            raise ValueError("Gzipped GeoJSON file path must be a path.")
        with gzip.open(gz_file_path, 'rt', encoding='utf-8') as file:
            for line in file:
                try:
                    data = json.loads(line)
                    if 'properties' in data and 'height' in data['properties']:
                        if data['properties']['height'] is None:
                            data['properties']['height'] = 0
                    else:
                        if 'properties' not in data:
                            data['properties'] = {}
                        data['properties']['height'] = 0
                    geojson_objects.append(data)
                except json.JSONDecodeError as e:
                    _logger.warning("Skipping line in %s due to JSONDecodeError: %s", gz_file_path, e)

    gdf = gpd.GeoDataFrame.from_features(geojson_objects)
    gdf.set_crs(epsg=4326, inplace=True)
    return gdf

