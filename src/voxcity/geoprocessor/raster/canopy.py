import warnings
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from numpy.typing import ArrayLike
import geopandas as gpd
import shapely
from shapely.geometry import Polygon, Point
from pyproj import CRS, Transformer

from ..utils import initialize_geod, calculate_distance, normalize_to_one_meter
from .core import calculate_grid_size, compute_grid_geometry, compute_cell_center_coords, normalize_gdf_crs, require_grid_geometry
from ...utils.logging import get_logger
from ...utils.orientation import from_rasterio_layout

_logger = get_logger(__name__)


def _cell_center_points(lons: ArrayLike, lats: ArrayLike) -> np.ndarray:
    """Vectorized [Point(lon, lat) for ...]: same coordinates, one GEOS call."""
    return shapely.points(np.asarray(lons, dtype=float), np.asarray(lats, dtype=float))


def _validate_meshsize(meshsize: float) -> None:
    if meshsize < 0.1:
        warnings.warn(
            f"meshsize={meshsize} is very small (< 0.1 m). Check that you are not passing degrees.",
            UserWarning, stacklevel=3,
        )
    elif meshsize > 1000:
        warnings.warn(
            f"meshsize={meshsize} is very large (> 1000 m). Check units.",
            UserWarning, stacklevel=3,
        )


def _ensure_active_geometry(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Ensure *gdf* has an active geometry column, returning the (possibly fixed) GeoDataFrame.

    Building and land-cover rasterizers already reject a table without
    geometry. Vegetation and DEM rasterization used to fail later with a
    GeoPandas AttributeError (ADR 0107).
    """
    if gdf is None:
        raise ValueError("GeoDataFrame must have a geometry column.")
    try:
        _ = gdf.crs  # fast check – succeeds when geometry column is active
        return gdf
    except AttributeError:
        if hasattr(gdf, "columns") and 'geometry' in gdf.columns:
            return gdf.set_geometry('geometry')
        raise ValueError("GeoDataFrame must have a geometry column.")


def create_vegetation_height_grid_from_gdf_polygon(
    veg_gdf: gpd.GeoDataFrame, mesh_size: float, polygon
) -> np.ndarray:
    """
    Create a vegetation height grid from a GeoDataFrame of vegetation polygons/objects.
    Cells with vegetation take the max height of intersecting features.
    Returns uv_m/SOUTH_UP grid (axis 0 = u/north, row 0 = southern origin edge).

    Uses :func:`compute_cell_center_coords` so rotated rectangles are handled
    correctly.
    """
    _validate_meshsize(mesh_size)
    veg_gdf = normalize_gdf_crs(_ensure_active_geometry(veg_gdf))

    if 'height' not in veg_gdf.columns:
        raise ValueError("Vegetation GeoDataFrame must have a 'height' column.")

    if isinstance(polygon, Polygon):
        rectangle_vertices = list(polygon.exterior.coords[:-1])
    elif isinstance(polygon, list):
        rectangle_vertices = polygon
    else:
        raise ValueError("polygon must be a list of (lon, lat) or a shapely Polygon.")

    cc = compute_cell_center_coords(rectangle_vertices, mesh_size)
    if cc is None:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    nx, ny = cc["grid_size"]
    dx, dy = cc["adj_mesh"]
    if nx <= 1 and ny <= 1 and dx < mesh_size and dy < mesh_size:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    center_lons = cc["lons"].ravel()
    center_lats = cc["lats"].ravel()

    grid_points = gpd.GeoDataFrame(
        geometry=_cell_center_points(center_lons, center_lats),
        crs="EPSG:4326"
    )

    joined = gpd.sjoin(
        grid_points,
        veg_gdf[['height', 'geometry']],
        how='left',
        predicate='intersects'
    )

    joined_agg = (
        joined.groupby(joined.index).agg({'height': 'max'})
    )

    veg_grid = np.zeros(nx * ny, dtype=float)
    # Vectorized form of: for each grouped cell, if height is not NaN, store
    # it. groupby() makes the index unique, so the assignment is unambiguous.
    agg_heights = joined_agg['height'].to_numpy(dtype=float)
    has_height = ~np.isnan(agg_heights)
    veg_grid[joined_agg.index.to_numpy()[has_height]] = agg_heights[has_height]

    veg_grid = veg_grid.reshape(nx, ny)
    return veg_grid


def create_dem_grid_from_gdf_polygon(
    terrain_gdf: gpd.GeoDataFrame, mesh_size: float, polygon
) -> np.ndarray:
    """
    Create a height grid from a terrain GeoDataFrame using nearest-neighbor sampling.
    Returns uv_m/SOUTH_UP grid (axis 0 = u/north, row 0 = southern origin edge).

    Uses :func:`compute_cell_center_coords` so rotated rectangles are handled
    correctly.

    ``None`` and an empty table mean there is no terrain to sample. CityGML
    returns ``None`` when a tile has no relief, and interpolating that used to
    crash generation (ADR 0097).
    """
    _validate_meshsize(mesh_size)

    if isinstance(polygon, Polygon):
        rectangle_vertices = list(polygon.exterior.coords[:-1])
    elif isinstance(polygon, list):
        rectangle_vertices = polygon
    else:
        raise ValueError("`polygon` must be a list of (lon, lat) or a shapely Polygon.")

    cc = compute_cell_center_coords(rectangle_vertices, mesh_size)
    if cc is None:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    nx, ny = cc["grid_size"]
    dx, dy = cc["adj_mesh"]
    if nx <= 1 and ny <= 1 and dx < mesh_size and dy < mesh_size:
        warnings.warn("Rectangle is smaller than mesh_size; returning empty array.")
        return np.array([])

    # No samples: a flat DEM of the model shape. Empty interpolation used to
    # fill the grid with NaN, and voxelization then failed on that NaN.
    if terrain_gdf is None or len(terrain_gdf) == 0:
        return np.zeros((nx, ny), dtype=float)

    terrain_gdf = normalize_gdf_crs(_ensure_active_geometry(terrain_gdf))

    center_lons = cc["lons"].ravel()
    center_lats = cc["lats"].ravel()

    grid_points = gpd.GeoDataFrame(
        geometry=_cell_center_points(center_lons, center_lats),
        crs="EPSG:4326"
    )

    if 'elevation' not in terrain_gdf.columns:
        raise ValueError("terrain_gdf must have an 'elevation' column.")

    try:
        clon = float(np.mean(center_lons))
        clat = float(np.mean(center_lats))
        zone = int((clon + 180.0) // 6) + 1
        epsg_proj = 32600 + zone if clat >= 0 else 32700 + zone
        terrain_proj = terrain_gdf.to_crs(epsg=epsg_proj)
        grid_points_proj = grid_points.to_crs(epsg=epsg_proj)

        grid_points_elev = gpd.sjoin_nearest(
            grid_points_proj,
            terrain_proj[['elevation', 'geometry']],
            how="left",
            distance_col="dist_to_terrain"
        )
        grid_points_elev.index = grid_points.index
    except Exception:  # pyproj CRS transform can fail for edge-case zones; fall back to unprojected join
        _logger.debug("Projected sjoin_nearest failed; retrying in original CRS", exc_info=True)
        grid_points_elev = gpd.sjoin_nearest(
            grid_points,
            terrain_gdf[['elevation', 'geometry']],
            how="left",
            distance_col="dist_to_terrain"
        )

    dem_grid = np.full(nx * ny, np.nan, dtype=float)
    # sjoin_nearest emits one row per equidistant match; the former per-row
    # loop let the last one win. Keep exactly that rule, then assign at once.
    elev = grid_points_elev['elevation']
    elev = elev[~elev.index.duplicated(keep='last')]
    dem_grid[elev.index.to_numpy()] = elev.to_numpy()

    dem_grid = dem_grid.reshape(nx, ny)
    # Points with only NaN elevations still interpolate to an all-NaN grid.
    # Voxelization cannot turn that into a height, so reject it here.
    if dem_grid.size and not np.isfinite(dem_grid).any():
        raise ValueError("terrain_gdf has no finite elevation values.")
    return dem_grid


_CROWN_CHUNK_CELLS = 2_000_000  # cap on cells materialised per batch


def _rasterize_point_crowns(
    canopy_top: np.ndarray,
    canopy_bottom: np.ndarray,
    alpha_m: np.ndarray,
    beta_m: np.ndarray,
    top_heights: np.ndarray,
    bot_heights: np.ndarray,
    diameters: np.ndarray,
    adjusted_meshsize: Sequence[float],
    i_centers_m: np.ndarray,
    j_centers_m: np.ndarray,
) -> None:
    """Max-composite ellipsoid tree crowns into the canopy grids, in place.

    Batched form of the per-tree window loop (ADR 0012). Trees are grouped by
    window size so every tree in a batch shares one (2*du+1, 2*dv+1) window,
    the per-cell crown heights use the same float operations as the loop, and
    np.maximum.at reproduces the loop's np.maximum updates exactly (max is
    order independent). As in the loop, a tree whose window holds no cell
    inside its crown writes nothing; otherwise every in-grid window cell gets
    max(old, crown or 0.0).
    """
    nx, ny = canopy_top.shape
    du_m, dv_m = adjusted_meshsize[0], adjusted_meshsize[1]
    radii = diameters / 2.0
    half = np.maximum((top_heights - bot_heights) / 2.0, 0.0)
    z0 = (top_heights + bot_heights) / 2.0
    du_cells = (radii / du_m + 2).astype(np.int64)
    dv_cells = (radii / dv_m + 2).astype(np.int64)
    i_center = (alpha_m / du_m).astype(np.int64)
    j_center = (beta_m / dv_m).astype(np.int64)
    flat_top = canopy_top.ravel()  # a view for the C-contiguous grids built here
    flat_bot = canopy_bottom.ravel()

    keys = du_cells * (int(dv_cells.max()) + 1) + dv_cells
    for key in np.unique(keys):
        group = np.flatnonzero(keys == key)
        du = int(du_cells[group[0]])
        dv = int(dv_cells[group[0]])
        di_off = np.arange(-du, du + 1)
        dj_off = np.arange(-dv, dv + 1)
        per_tree = di_off.size * dj_off.size
        step = max(1, _CROWN_CHUNK_CELLS // per_tree)
        for s in range(0, group.size, step):
            t = group[s:s + step]
            ii = i_center[t][:, None] + di_off[None, :]          # (n, wi)
            jj = j_center[t][:, None] + dj_off[None, :]          # (n, wj)
            ok_i = (ii >= 0) & (ii < nx)
            ok_j = (jj >= 0) & (jj < ny)
            ic = i_centers_m[np.clip(ii, 0, nx - 1)]
            jc = j_centers_m[np.clip(jj, 0, ny - 1)]
            di = (ic - alpha_m[t][:, None])[:, :, None]
            dj = (jc - beta_m[t][:, None])[:, None, :]
            r = np.sqrt(di * di + dj * dj)                       # (n, wi, wj)
            rad = radii[t][:, None, None]
            valid = ok_i[:, :, None] & ok_j[:, None, :]
            within = (r <= rad) & valid
            hit = within.reshape(len(t), -1).any(axis=1)
            if not hit.any():
                continue
            ratio = np.clip(r / np.maximum(rad, 1e-9), 0.0, 1.0)
            factor = np.sqrt(1.0 - ratio * ratio)
            a = half[t][:, None, None]
            zc = z0[t][:, None, None]
            top_vals = np.where(within, zc + a * factor, 0.0)
            bot_vals = np.where(within, zc - a * factor, 0.0)
            write = valid & hit[:, None, None]
            flat_idx = (ii[:, :, None] * ny + jj[:, None, :])[write]
            np.maximum.at(flat_top, flat_idx, top_vals[write])
            np.maximum.at(flat_bot, flat_idx, bot_vals[write])
    if not np.shares_memory(flat_top, canopy_top):
        canopy_top[...] = flat_top.reshape(nx, ny)
    if not np.shares_memory(flat_bot, canopy_bottom):
        canopy_bottom[...] = flat_bot.reshape(nx, ny)


def create_canopy_grids_from_tree_gdf(
    tree_gdf: gpd.GeoDataFrame, meshsize: float, rectangle_vertices: Sequence[Tuple[float, float]]
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create canopy top and bottom height grids from a tree GeoDataFrame.
    
    Supports both Point geometries (individual trees with ellipsoid crowns) and
    Polygon geometries (forest/wood areas with flat canopy).
    
    Args:
        tree_gdf: GeoDataFrame with columns:
            - geometry: Point or Polygon/MultiPolygon
            - top_height: Height to canopy top (meters)
            - bottom_height: Height to canopy bottom (meters)
            - crown_diameter: Crown diameter (meters, used for Point geometries)
            - geometry_type (optional): 'point' or 'polygon' to distinguish geometry types
        meshsize: Grid cell size in meters
        rectangle_vertices: List of (lon, lat) tuples defining the area
        
    Returns:
        tuple: (canopy_height_grid, canopy_bottom_height_grid)
    """
    if tree_gdf is None or len(tree_gdf) == 0:
        # Empty 1-D arrays used to escape here. Sequential get_voxcity then
        # failed the voxel shape check, and parallel mode treated the mismatch
        # as a Static canopy fallback (ADR 0093).
        _validate_meshsize(meshsize)
        grid_shape = require_grid_geometry(rectangle_vertices, meshsize)["grid_size"]
        zeros = np.zeros(grid_shape, dtype=float)
        return zeros, zeros.copy()

    _validate_meshsize(meshsize)
    required_cols = ['top_height', 'bottom_height', 'crown_diameter', 'geometry']
    for col in required_cols:
        if col not in tree_gdf.columns:
            raise ValueError(f"tree_gdf must contain '{col}' column.")

    tree_gdf = normalize_gdf_crs(_ensure_active_geometry(tree_gdf))

    geom = require_grid_geometry(rectangle_vertices, meshsize)
    origin = geom["origin"]
    side_1, side_2 = geom["side_1"], geom["side_2"]
    u_vec, v_vec = geom["u_vec"], geom["v_vec"]
    grid_size, adjusted_meshsize = geom["grid_size"], geom["adj_mesh"]
    nx, ny = grid_size[0], grid_size[1]

    i_centers_m = (np.arange(nx) + 0.5) * adjusted_meshsize[0]
    j_centers_m = (np.arange(ny) + 0.5) * adjusted_meshsize[1]

    canopy_top = np.zeros((nx, ny), dtype=float)
    canopy_bottom = np.zeros((nx, ny), dtype=float)

    transform_mat = np.column_stack((u_vec, v_vec))
    try:
        transform_inv = np.linalg.inv(transform_mat)
    except np.linalg.LinAlgError:
        transform_inv = np.linalg.pinv(transform_mat)

    # Separate point trees and polygon trees
    has_geometry_type = 'geometry_type' in tree_gdf.columns
    
    # Process polygon geometries first (they form the base layer)
    if has_geometry_type:
        polygon_gdf = tree_gdf[tree_gdf['geometry_type'] == 'polygon']
    else:
        # Detect polygon geometries by geometry type
        polygon_mask = tree_gdf.geometry.apply(
            lambda g: g is not None and g.geom_type in ['Polygon', 'MultiPolygon']
        )
        polygon_gdf = tree_gdf[polygon_mask]
    
    if len(polygon_gdf) > 0:
        # Rasterize polygon geometries
        # Note: We need to match the coordinate system used by individual trees
        # The grid uses origin = rectangle_vertices[0] (typically SW corner)
        # with i increasing along side_1 and j increasing along side_2
        from rasterio import features
        from affine import Affine
        
        # Build a rasterio Affine that maps (col=u_axis, row=v_axis) → (lon, lat).
        # Works for axis-aligned and rotated rectangles via grid_geom u_vec/v_vec.
        du, dv = adjusted_meshsize[0], adjusted_meshsize[1]
        raster_transform = Affine(
            du * u_vec[0], dv * v_vec[0], float(origin[0]),
            du * u_vec[1], dv * v_vec[1], float(origin[1]),
        )
        
        # OPTIMIZATION: Group polygons by height to batch rasterize
        # This reduces the number of rasterization calls significantly
        height_groups: Dict[Any, Any] = {}
        for _, row in polygon_gdf.iterrows():
            geom = row['geometry']
            if geom is None or geom.is_empty:
                continue
            
            top_h = float(row.get('top_height', 0.0) or 0.0)
            bot_h = float(row.get('bottom_height', 0.0) or 0.0)
            
            if top_h <= 0:
                continue
            if bot_h < 0:
                bot_h = 0.0
            if bot_h > top_h:
                top_h, bot_h = bot_h, top_h
            
            height_key = (top_h, bot_h)
            if height_key not in height_groups:
                height_groups[height_key] = []
            
            # Collect geometries for this height group
            if geom.geom_type == 'Polygon':
                height_groups[height_key].append(geom)
            else:  # MultiPolygon
                height_groups[height_key].extend(geom.geoms)
        
        # Batch rasterize each height group
        for (top_h, bot_h), geometries in height_groups.items():
            if not geometries:
                continue
            
            try:
                # Create shapes list with value 1 for all geometries in this group
                shapes = [(geom, 1) for geom in geometries]
                
                # Rasterio writes (rows=v_axis, cols=u_axis) → shape (ny, nx).
                # Transpose to (nx, ny) = uv_m layout.
                raw = np.zeros((ny, nx), dtype=np.uint8)
                features.rasterize(
                    shapes=shapes,
                    out=raw,
                    transform=raster_transform,
                    all_touched=False
                )
                mask = from_rasterio_layout(raw)  # shape (nx, ny), uv_m layout
                
                # Apply heights where mask is set (using maximum to preserve higher trees)
                polygon_cells = mask == 1
                canopy_top = np.where(
                    polygon_cells & (top_h > canopy_top),
                    top_h,
                    canopy_top
                )
                canopy_bottom = np.where(
                    polygon_cells & (canopy_top > 0) & ((canopy_bottom == 0) | (bot_h > canopy_bottom)),
                    bot_h,
                    canopy_bottom
                )
            except (ValueError, RuntimeError):
                _logger.debug("Skipping height group during canopy rasterization", exc_info=True)
                continue

    # Process point geometries (individual trees with ellipsoid crowns)
    if has_geometry_type:
        point_gdf = tree_gdf[tree_gdf['geometry_type'] == 'point']
    else:
        point_mask = tree_gdf.geometry.apply(
            lambda g: g is not None and g.geom_type == 'Point'
        )
        point_gdf = tree_gdf[point_mask]

    if len(point_gdf) > 0:
        # OPTIMIZATION: Pre-extract all data as numpy arrays to avoid repeated attribute access
        # Filter valid trees first
        valid_mask = (
            point_gdf.geometry.notna() & 
            (point_gdf['crown_diameter'] > 0) & 
            (point_gdf['top_height'] > 0)
        )
        valid_gdf = point_gdf[valid_mask]
        
        if len(valid_gdf) > 0:
            # Extract coordinates and attributes as arrays
            coords = np.array([(g.x, g.y) for g in valid_gdf.geometry])
            top_heights = valid_gdf['top_height'].fillna(0).values.astype(float)
            bot_heights = valid_gdf['bottom_height'].fillna(0).values.astype(float)
            diameters = valid_gdf['crown_diameter'].fillna(0).values.astype(float)
            
            # Fix bottom heights
            bot_heights = np.clip(bot_heights, 0, None)
            swap_mask = bot_heights > top_heights
            top_heights[swap_mask], bot_heights[swap_mask] = bot_heights[swap_mask], top_heights[swap_mask]
            
            # Vectorized coordinate transformation for all trees at once
            deltas = coords - origin  # Shape: (n_trees, 2)
            alpha_beta = (transform_inv @ deltas.T).T  # Shape: (n_trees, 2)
            alpha_m_all = alpha_beta[:, 0]
            beta_m_all = alpha_beta[:, 1]
            
            _rasterize_point_crowns(
                canopy_top, canopy_bottom, alpha_m_all, beta_m_all,
                top_heights, bot_heights, diameters, adjusted_meshsize,
                i_centers_m, j_centers_m,
            )

    canopy_bottom = np.minimum(canopy_bottom, canopy_top)
    return canopy_top, canopy_bottom




