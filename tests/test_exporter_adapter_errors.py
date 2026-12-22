"""V46 (ADR 0046): MagicaVoxel/OBJ adapters must not swallow export failures."""
import numpy as np
import pytest

from tests.conftest import make_city
from voxcity.exporter.magicavoxel import MagicaVoxelExporter
from voxcity.exporter.obj import OBJExporter


def test_magicavoxel_adapter_propagates_write_failure(monkeypatch, tmp_path):
    city = make_city()

    def boom(*_a, **_k):
        raise OSError("disk full")

    monkeypatch.setattr("voxcity.exporter.magicavoxel.export_magicavoxel_vox", boom)
    with pytest.raises(OSError, match="disk full"):
        MagicaVoxelExporter().export(city, str(tmp_path), "chunk")


def test_obj_adapter_propagates_write_failure(monkeypatch, tmp_path):
    city = make_city()
    city.voxels.classes[0, 0, 0] = 1

    def boom(*_a, **_k):
        raise OSError("disk full")

    monkeypatch.setattr("voxcity.exporter.obj.export_obj", boom)
    with pytest.raises(OSError, match="disk full"):
        OBJExporter().export(city, str(tmp_path), "city")


def test_magicavoxel_adapter_still_exports_voxcity(tmp_path):
    city = make_city()
    city.voxels.classes[0, 0, 0] = 1
    out = MagicaVoxelExporter().export(city, str(tmp_path), "chunk")
    assert out == str(tmp_path)
    assert any(p.suffix == ".vox" for p in tmp_path.iterdir())


def test_obj_adapter_still_exports_voxcity(tmp_path):
    city = make_city()
    city.voxels.classes[0, 0, 0] = 1
    out = OBJExporter().export(city, str(tmp_path), "city")
    assert out.endswith("city.obj")
    assert (tmp_path / "city.obj").exists()


def test_magicavoxel_adapter_rejects_wrong_type(tmp_path):
    with pytest.raises(TypeError, match="VoxCity or a 3D numpy array"):
        MagicaVoxelExporter().export("nope", str(tmp_path), "chunk")


def test_obj_adapter_rejects_wrong_type(tmp_path):
    with pytest.raises(TypeError, match="MeshCollection"):
        OBJExporter().export("nope", str(tmp_path), "city")


def test_magicavoxel_adapter_accepts_ndarray(tmp_path):
    array = np.zeros((2, 2, 2), dtype=np.int8)
    array[0, 0, 0] = 1
    MagicaVoxelExporter().export(array, str(tmp_path), "chunk")
    assert any(p.suffix == ".vox" for p in tmp_path.iterdir())
