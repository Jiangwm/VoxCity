"""
Selection and filtering helpers for building footprints.
"""

from typing import List, Dict, Tuple

from shapely.geometry import Polygon, Point, shape
from shapely.errors import ShapelyError

from .utils import validate_polygon_coordinates
from ..utils.logging import get_logger

# Building rasterization accepts MultiPolygon footprints. Landmark lookup
# used to skip anything that was not a plain Polygon, so those buildings
# appeared in the id grid and could not be selected (ADR 0100).
_FOOTPRINT_TYPES = frozenset({"Polygon", "MultiPolygon"})


def _is_building_footprint(geom):
    return geom is not None and getattr(geom, "geom_type", None) in _FOOTPRINT_TYPES


def _require_building_geometry(building_gdf):
    """Return *building_gdf* with an active geometry column, or raise ValueError.

    Building rasterization already rejects a table without geometry. Landmark
    lookup used to fail later with a GeoPandas AttributeError (ADR 0110).
    """
    if building_gdf is None:
        raise ValueError("Building GeoDataFrame must have a geometry column.")
    try:
        _ = building_gdf.geometry
        return building_gdf
    except AttributeError:
        if (
            hasattr(building_gdf, "columns")
            and "geometry" in building_gdf.columns
            and hasattr(building_gdf, "set_geometry")
        ):
            return building_gdf.set_geometry("geometry")
        raise ValueError("Building GeoDataFrame must have a geometry column.")


def filter_buildings(geojson_data, plotting_box):
    """
    Filter building features that intersect with a given bounding box.
    """
    logger = get_logger(__name__)
    filtered_features = []

    # Land-cover GeoJSON polygons already raise ValueError when geometry is
    # missing. This filter used to fail later with KeyError or TypeError
    # (ADR 0129).
    if geojson_data is None:
        raise ValueError("Building GeoJSON must be a list of features.")
    # Landmark lookup already raises ValueError when the query geometry is
    # missing. This filter used to fail later with AttributeError (ADR 0134).
    if plotting_box is None or not hasattr(plotting_box, "intersects"):
        raise ValueError("Plotting box must be a geometry.")

    for feature in geojson_data:
        geometry = feature.get("geometry") if hasattr(feature, "get") else None
        if geometry is None:
            raise ValueError("Building GeoJSON feature must have a geometry.")
        if not validate_polygon_coordinates(geometry):
            logger.warning("Skipping feature with invalid geometry: %s", geometry)
            continue

        try:
            geom = shape(geometry)
            if not geom.is_valid:
                logger.warning("Skipping invalid geometry: %s", geom)
                continue

            if plotting_box.intersects(geom):
                filtered_features.append(feature)

        except ShapelyError as e:
            logger.warning("Skipping feature due to geometry error: %s", e)

    return filtered_features


def find_building_containing_point(building_gdf, target_point):
    """
    Find building IDs that contain a given point in their footprint.
    """
    building_gdf = _require_building_geometry(building_gdf)
    # Drawn-polygon lookup already raises ValueError when vertices are
    # missing. This query used to fail later with TypeError or IndexError
    # (ADR 0132).
    if target_point is None or not hasattr(target_point, "__getitem__"):
        raise ValueError("Target point must be a coordinate pair.")
    try:
        x = target_point[0]
        y = target_point[1]
    except (IndexError, KeyError, TypeError):
        raise ValueError("Target point must be a coordinate pair.")
    point = Point(x, y)

    # Rasterization fills a missing id column with row positions. Landmark
    # lookup used to return None for those same footprints (ADR 0120).
    has_id = "id" in building_gdf.columns
    id_list = []
    for position, (_, row) in enumerate(building_gdf.iterrows()):
        if not _is_building_footprint(row.geometry):
            continue
        if row.geometry.contains(point):
            id_list.append(row["id"] if has_id else position)

    return id_list


def get_buildings_in_drawn_polygon(building_gdf, drawn_polygons, operation='within'):
    """
    Find buildings that intersect with or are contained within user-drawn polygons.
    """
    building_gdf = _require_building_geometry(building_gdf)
    if not drawn_polygons:
        return []

    included_building_ids = set()
    has_id = "id" in building_gdf.columns

    for polygon_data in drawn_polygons:
        # Building GeoJSON filtering already raises ValueError when a
        # feature has no geometry. This lookup used to fail later with
        # KeyError or TypeError (ADR 0131).
        if polygon_data is None or not hasattr(polygon_data, "get") or "vertices" not in polygon_data:
            raise ValueError("Drawn polygon must have vertices.")
        vertices = polygon_data["vertices"]
        drawn_polygon_shapely = Polygon(vertices)

        for position, (_, row) in enumerate(building_gdf.iterrows()):
            if not _is_building_footprint(row.geometry):
                continue

            building_id = row["id"] if has_id else position
            if operation == 'intersect':
                if row.geometry.intersects(drawn_polygon_shapely):
                    included_building_ids.add(building_id)
            elif operation == 'within':
                if row.geometry.within(drawn_polygon_shapely):
                    included_building_ids.add(building_id)
            else:
                raise ValueError("operation must be 'intersect' or 'within'")

    return list(included_building_ids)


