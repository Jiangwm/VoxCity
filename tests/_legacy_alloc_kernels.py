"""Verbatim pre-V15 copies of two per-face numba kernels (ADR 0015).

They allocate a 3-element array per ray; the current kernels pass scalars.
Used only by tests/test_scalar_ray_kernels.py, which compiles both with JIT
and requires bit-identical output. Not collected by pytest (leading underscore).
"""
import numpy as np
from numba import njit, prange

from voxcity.simulator.common.geometry import _build_face_basis
from voxcity.simulator.solar.radiation import _trace_direct_masked
from voxcity.simulator.visibility.view import _ray_visibility_contrib


@njit(parallel=True, cache=False, fastmath=True, nogil=True)
def legacy_view_factor_faces_chunk(face_centers, face_normals, hemisphere_dirs, vox_is_tree, vox_is_target, vox_is_allowed, vox_is_opaque, meshsize, att, att_cutoff, grid_bounds_real, boundary_epsilon, inclusion_mode, trees_are_targets):
    n_faces = face_centers.shape[0]
    out = np.empty(n_faces, dtype=np.float64)
    for f in prange(n_faces):
        center = face_centers[f]
        normal = face_normals[f]
        is_vertical = (abs(normal[2]) < 0.01)
        on_x_min = (abs(center[0] - grid_bounds_real[0,0]) < boundary_epsilon)
        on_y_min = (abs(center[1] - grid_bounds_real[0,1]) < boundary_epsilon)
        on_x_max = (abs(center[0] - grid_bounds_real[1,0]) < boundary_epsilon)
        on_y_max = (abs(center[1] - grid_bounds_real[1,1]) < boundary_epsilon)
        if is_vertical and (on_x_min or on_y_min or on_x_max or on_y_max):
            out[f] = np.nan
            continue
        u, v, n = _build_face_basis(normal)
        ox = center[0] / meshsize + n[0] * 0.51
        oy = center[1] / meshsize + n[1] * 0.51
        oz = center[2] / meshsize + n[2] * 0.51
        origin = np.array((ox, oy, oz))
        vis_sum = 0.0
        valid = 0
        for i in range(hemisphere_dirs.shape[0]):
            lx = hemisphere_dirs[i,0]; ly = hemisphere_dirs[i,1]; lz = hemisphere_dirs[i,2]
            dx = u[0]*lx + v[0]*ly + n[0]*lz
            dy = u[1]*lx + v[1]*ly + n[1]*lz
            dz = u[2]*lx + v[2]*ly + n[2]*lz
            if (dx*n[0] + dy*n[1] + dz*n[2]) <= 0.0:
                continue
            contrib = _ray_visibility_contrib(origin, np.array((dx, dy, dz)), vox_is_tree, vox_is_target, vox_is_allowed, vox_is_opaque, att, att_cutoff, inclusion_mode, trees_are_targets)
            vis_sum += contrib
            valid += 1
        out[f] = 0.0 if valid == 0 else (vis_sum / valid)
    return out


@njit(parallel=True, cache=False, fastmath=True, nogil=True)
def legacy_faces_timeseries(
    face_centers,
    face_normals,
    face_svf,
    sun_dirs_arr,      # shape (T, 3)
    DNI_arr,           # shape (T,)
    DHI_arr,           # shape (T,)
    vox_is_tree,
    vox_is_opaque,
    meshsize,
    att,
    x_min, y_min, z_min,
    x_max, y_max, z_max,
    boundary_epsilon,
    t_start, t_end,              # [start, end) indices
    time_step_hours
):
    n_faces = face_centers.shape[0]
    out_dir  = np.zeros(n_faces, dtype=np.float64)
    out_diff = np.zeros(n_faces, dtype=np.float64)
    out_glob = np.zeros(n_faces, dtype=np.float64)

    for fidx in prange(n_faces):
        center = face_centers[fidx]
        normal = face_normals[fidx]
        svf = face_svf[fidx]

        # Boundary vertical exclusion
        is_vertical = (abs(normal[2]) < 0.01)
        on_x_min = (abs(center[0] - x_min) < boundary_epsilon)
        on_y_min = (abs(center[1] - y_min) < boundary_epsilon)
        on_x_max = (abs(center[0] - x_max) < boundary_epsilon)
        on_y_max = (abs(center[1] - y_max) < boundary_epsilon)
        if is_vertical and (on_x_min or on_y_min or on_x_max or on_y_max):
            out_dir[fidx]  = np.nan
            out_diff[fidx] = np.nan
            out_glob[fidx] = np.nan
            continue

        if svf != svf:
            out_dir[fidx]  = np.nan
            out_diff[fidx] = np.nan
            out_glob[fidx] = np.nan
            continue

        accum_dir = 0.0
        accum_diff = 0.0
        accum_glob = 0.0

        # Precompute ray origin (voxel coords) once per face
        offset_vox = 0.1
        ox = center[0]/meshsize + normal[0]*offset_vox
        oy = center[1]/meshsize + normal[1]*offset_vox
        oz = center[2]/meshsize + normal[2]*offset_vox
        origin = np.array((ox, oy, oz), dtype=np.float64)

        for t in range(t_start, t_end):
            dni = DNI_arr[t]
            dhi = DHI_arr[t]
            sd0 = sun_dirs_arr[t, 0]
            sd1 = sun_dirs_arr[t, 1]
            sd2 = sun_dirs_arr[t, 2]
            # Below horizon -> diffuse only
            if sd2 <= 0.0:
                diff_val = svf * dhi
                if diff_val > dhi:
                    diff_val = dhi
                accum_diff += diff_val * time_step_hours
                accum_glob += diff_val * time_step_hours
                continue

            # Direct
            cos_inc = normal[0]*sd0 + normal[1]*sd1 + normal[2]*sd2
            direct_val = 0.0
            if (dni > 0.0) and (cos_inc > 0.0):
                blocked, T = _trace_direct_masked(
                    vox_is_tree,
                    vox_is_opaque,
                    origin,
                    np.array((sd0, sd1, sd2), dtype=np.float64),
                    att
                )
                if not blocked:
                    direct_val = dni * cos_inc * T

            diff_val = svf * dhi
            if diff_val > dhi:
                diff_val = dhi

            accum_dir  += direct_val * time_step_hours
            accum_diff += diff_val   * time_step_hours
            accum_glob += (direct_val + diff_val) * time_step_hours

        out_dir[fidx]  = accum_dir
        out_diff[fidx] = accum_diff
        out_glob[fidx] = accum_glob

    return out_dir, out_diff, out_glob
