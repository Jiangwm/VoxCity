"""Offline characterization tests for exporter entry points that had no tests (V25)."""
import sys

import numpy as np
import pytest

from voxcity.exporter import cityles as cl
from voxcity.exporter import envimet as ev
from voxcity.exporter import magicavoxel as mv


# ---------------------------------------------------------------- ENVI-met

def test_envimet_matrix_serializers_are_north_first():
    # SOUTH_UP input: row 0 is south, ENVI-met wants north first.
    assert ev.envimet_matrix_to_string(np.array([[1, 2], [3, 4]])) == "     3,4\n     1,2"
    # Integer variant rounds half up.
    out = ev.envimet_matrix_to_string_int(np.array([[1.6, 2.4], [3.5, 0.49]]))
    assert out == "     4,0\n     2,2"


def test_envimet_save_file_creates_parent_dirs(tmp_path):
    target = tmp_path / "new" / "sub" / "f.INX"
    ev.save_file("ä<x/>", str(target))
    assert target.read_text(encoding="utf-8") == "ä<x/>"
    ev.save_file("y", str(target))  # overwrite
    assert target.read_text(encoding="utf-8") == "y"


def test_envimet_save_file_bare_filename(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ev.save_file("z", "plain.txt")
    assert (tmp_path / "plain.txt").read_text() == "z"


# ---------------------------------------------------------------- CityLES

def test_cityles_export_dem_clamps_negative_and_is_one_based(tmp_path):
    cl.export_dem(np.array([[-2.0, 1.25], [3.0, 4.0]]), tmp_path)
    assert (tmp_path / "dem.txt").read_text().splitlines() == [
        "1 1 0.0", "2 1 1.2", "1 2 3.0", "2 2 4.0"]


def test_cityles_export_vmap_removes_trees_under_buildings(tmp_path):
    cl.export_vmap(np.array([[10.0, 0.0], [5.0, 8.0]]), tmp_path,
                   building_height_grid=np.array([[0, 0], [0, 3]]))
    lines = (tmp_path / "vmap.txt").read_text().splitlines()
    assert lines[0] == "2"
    assert lines[1:] == ["1 1 3.0 10.0 101", "2 1 0.0 0.0 101",
                         "1 2 1.5 5.0 101", "2 2 0.0 0.0 101"]


def test_cityles_export_vmap_explicit_canopy_bottom_is_clipped(tmp_path):
    cl.export_vmap(np.array([[10.0, 4.0]]), tmp_path,
                   canopy_bottom_height_grid=np.array([[2.0, 9.0]]))
    lines = (tmp_path / "vmap.txt").read_text().splitlines()
    assert lines == ["2", "1 1 2.0 10.0 101", "2 1 4.0 4.0 101"]


def test_cityles_export_lonlat_spans_rectangle(tmp_path):
    rect = [(139.0, 35.0), (139.0, 35.1), (139.2, 35.1), (139.2, 35.0)]
    cl.export_lonlat(rect, (2, 3), tmp_path)
    lines = (tmp_path / "lonlat.txt").read_text().splitlines()
    assert len(lines) == 6
    assert lines[0] == "1 1 139.0000000 35.00000000"
    assert lines[2] == "3 1 139.2000000 35.00000000"
    assert lines[5] == "3 2 139.2000000 35.10000000"


def test_cityles_ensure_converted_land_cover_matches_convert_land_cover():
    from voxcity.utils.lc import convert_land_cover

    grid = np.array([[1, 2], [3, 4]])
    np.testing.assert_array_equal(
        cl.ensure_converted_land_cover(grid, "OpenStreetMap"),
        convert_land_cover(grid, "OpenStreetMap"))


# ---------------------------------------------------------------- MagicaVoxel

CMAP = {1: [255, 0, 0], -3: [0, 0, 255]}


def test_export_large_voxel_model_chunks_and_mapping(tmp_path):
    a = np.zeros((5, 4, 3), dtype=int)
    a[0, 0, 0] = 1
    a[4, 3, 2] = -3
    vm, pal = mv.export_large_voxel_model(a, CMAP, str(tmp_path / "m"), max_size=2)
    files = sorted(p.name for p in (tmp_path / "m").iterdir())
    assert len(files) == 3 * 2 * 2 and files[0] == "chunk_0_0_0.vox" and files[-1] == "chunk_2_1_1.vox"
    assert vm == {1: 2, -3: 3, 0: 0}
    assert pal.shape == (256, 4)


def test_export_large_voxel_model_empty_array_returns_mapping(tmp_path):
    vm, pal = mv.export_large_voxel_model(np.zeros((0, 3, 3), int), CMAP, str(tmp_path / "e"))
    assert vm == {1: 2, -3: 3, 0: 0}
    assert pal.shape == (256, 4)
    assert list((tmp_path / "e").iterdir()) == []


# ---------------------------------------------------------------- NetCDF -> OBJ

def test_export_netcdf_to_obj_missing_skimage_raises_clear_error(tmp_path, monkeypatch):
    pytest.importorskip("xarray")
    pytest.importorskip("trimesh")
    from voxcity.exporter.obj import export_netcdf_to_obj

    monkeypatch.setitem(sys.modules, "skimage", None)
    with pytest.raises(ImportError, match="scikit-image"):
        export_netcdf_to_obj("a.nc", "b.nc", "lonlat.txt", str(tmp_path))
