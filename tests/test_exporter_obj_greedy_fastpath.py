"""Differential test for the faster greedy meshing in exporter/obj.py (ADR 0006).

The reference functions below are the verbatim pre-optimization
create_face_vertices / mesh_faces (docstrings stripped). export_obj must
write byte-identical OBJ and MTL files with either implementation.
"""
import numpy as np
import pytest

from voxcity.exporter import obj as obj_mod
from voxcity.exporter.obj import _greedy_rectangles, export_obj, mesh_faces


def _legacy_create_face_vertices(coords, positive_direction, axis):
    # Y-axis faces need special handling due to OpenGL coordinate system
    if axis == 'y':
        if positive_direction:  # +Y face
            return [coords[3], coords[2], coords[1], coords[0]]  # Reverse order for +Y
        else:  # -Y face
            return [coords[0], coords[1], coords[2], coords[3]]  # Standard order for -Y
    else:
        # For X and Z faces, use consistent winding order
        if positive_direction:
            return [coords[0], coords[3], coords[2], coords[1]]
        else:
            return [coords[0], coords[1], coords[2], coords[3]]


def _legacy_mesh_faces(mask, layer_index, axis, positive_direction, normal_idx, voxel_size_m, 
              vertex_dict, vertex_list, faces_per_material, voxel_value_to_material):

    voxel_size = voxel_size_m

    # Create copy to avoid modifying original mask
    mask = mask.copy()
    h, w = mask.shape
    
    # Track which voxels have been processed
    visited = np.zeros_like(mask, dtype=bool)

    # Iterate through each position in the mask
    for u in range(h):
        v = 0
        while v < w:
            # Skip if already visited or empty voxel
            if visited[u, v] or mask[u, v] == 0:
                v += 1
                continue

            voxel_value = mask[u, v]
            material_name = voxel_value_to_material[voxel_value]

            # Greedy meshing: Find maximum width of consecutive same-value voxels
            width = 1
            while v + width < w and mask[u, v + width] == voxel_value and not visited[u, v + width]:
                width += 1

            # Find maximum height of same-value voxels
            height = 1
            done = False
            while u + height < h and not done:
                for k in range(width):
                    if mask[u + height, v + k] != voxel_value or visited[u + height, v + k]:
                        done = True
                        break
                if not done:
                    height += 1

            # Mark processed voxels as visited
            visited[u:u + height, v:v + width] = True

            # Generate vertex coordinates based on axis orientation
            if axis == 'x':
                i = float(layer_index) * voxel_size
                y0 = float(u) * voxel_size
                y1 = float(u + height) * voxel_size
                z0 = float(v) * voxel_size
                z1 = float(v + width) * voxel_size
                coords = [
                    (i, y0, z0),
                    (i, y1, z0),
                    (i, y1, z1),
                    (i, y0, z1),
                ]
            elif axis == 'y':
                i = float(layer_index) * voxel_size
                x0 = float(u) * voxel_size
                x1 = float(u + height) * voxel_size
                z0 = float(v) * voxel_size
                z1 = float(v + width) * voxel_size
                coords = [
                    (x0, i, z0),
                    (x1, i, z0),
                    (x1, i, z1),
                    (x0, i, z1),
                ]
            elif axis == 'z':
                i = float(layer_index) * voxel_size
                x0 = float(u) * voxel_size
                x1 = float(u + height) * voxel_size
                y0 = float(v) * voxel_size
                y1 = float(v + width) * voxel_size
                coords = [
                    (x0, y0, i),
                    (x1, y0, i),
                    (x1, y1, i),
                    (x0, y1, i),
                ]
            else:
                continue

            # Convert to right-handed coordinate system
            coords = [(c[2], c[1], c[0]) for c in coords]
            face_vertices = _legacy_create_face_vertices(coords, positive_direction, axis)

            # Convert vertices to indices, adding new vertices as needed
            indices = []
            for coord in face_vertices:
                if coord not in vertex_dict:
                    vertex_list.append(coord)
                    vertex_dict[coord] = len(vertex_list)
                indices.append(vertex_dict[coord])

            # Create triangulated faces with proper winding order
            if axis == 'y':
                faces = [
                    {'vertices': [indices[2], indices[1], indices[0]], 'normal_idx': normal_idx},
                    {'vertices': [indices[3], indices[2], indices[0]], 'normal_idx': normal_idx}
                ]
            else:
                faces = [
                    {'vertices': [indices[0], indices[1], indices[2]], 'normal_idx': normal_idx},
                    {'vertices': [indices[0], indices[2], indices[3]], 'normal_idx': normal_idx}
                ]

            # Store faces by material
            if material_name not in faces_per_material:
                faces_per_material[material_name] = []
            faces_per_material[material_name].extend(faces)

            v += width


def _random_voxels(shape, seed, values=(-3, -2, 1, 2, 5, 9, 11), fill=0.35):
    rng = np.random.default_rng(seed)
    arr = rng.choice(np.array(values, dtype=np.int8), size=shape)
    arr[rng.random(shape) > fill] = 0
    # a few solid blocks so greedy merging produces large rectangles
    arr[2:6, 1:5, 0:3] = -3
    return arr


def _export(out_dir, arr, voxel_size):
    # Same file name for both runs: the OBJ embeds "mtllib <name>.mtl".
    export_obj(arr, str(out_dir), "city", voxel_size=voxel_size)
    return ((out_dir / "city.obj").read_bytes(), (out_dir / "city.mtl").read_bytes())


@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("voxel_size", [1.0, 2.0, 0.7])
def test_export_obj_bytes_match_legacy(tmp_path, monkeypatch, seed, voxel_size):
    arr = _random_voxels((9, 11, 7), seed)
    new = _export(tmp_path / "new", arr, voxel_size)
    monkeypatch.setattr(obj_mod, "mesh_faces", _legacy_mesh_faces)
    old = _export(tmp_path / "old", arr, voxel_size)
    assert new == old


@pytest.mark.parametrize("axis", ["x", "y", "z"])
@pytest.mark.parametrize("positive", [True, False])
def test_mesh_faces_state_matches_legacy(axis, positive):
    rng = np.random.default_rng(3)
    mask = rng.choice(np.array([0, 0, 1, 2, -3], dtype=np.int32), size=(8, 10))
    mask[1:4, 2:7] = 2
    v2m = {np.int32(1): "m1", np.int32(2): "m2", np.int32(-3): "m3"}
    got = ({}, [], {})
    ref = ({}, [], {})
    for state, fn in ((got, mesh_faces), (ref, _legacy_mesh_faces)):
        # pre-seed shared state as export_obj does across layers
        state[1].append((0.0, 0.0, 0.0))
        state[0][(0.0, 0.0, 0.0)] = 1
        fn(mask, 3, axis, positive, 4, 1.5, state[0], state[1], state[2], v2m)
    assert got[1] == ref[1]
    assert got[0] == ref[0]
    assert got[2] == ref[2]
    assert list(got[2]) == list(ref[2])


def test_greedy_rectangles_cover_mask_exactly():
    rng = np.random.default_rng(5)
    mask = rng.choice(np.array([0, 1, 2], dtype=np.int16), size=(12, 15))
    cover = np.zeros_like(mask)
    for u, v, w, h, val in _greedy_rectangles(mask):
        assert (mask[u:u + h, v:v + w] == val).all()
        assert (cover[u:u + h, v:v + w] == 0).all()
        cover[u:u + h, v:v + w] = val
    np.testing.assert_array_equal(cover, mask)


def test_empty_mask_and_unknown_axis_add_nothing():
    state = ({}, [], {})
    mesh_faces(np.zeros((4, 4), dtype=np.int8), 0, "x", True, 1, 1.0, *state, {})
    mesh_faces(np.ones((4, 4), dtype=np.int8), 0, "w", True, 1, 1.0, *state, {1: "m"})
    assert state == ({}, [], {})
