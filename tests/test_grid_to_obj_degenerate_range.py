"""V40 (ADR 0039): the simulators' obj_export no longer crashes on vmin == vmax.

Uniform maps (open flat field, cumulative irradiance) and all-zero
night-time irradiance maps (vmin 0, vmax = data max 0) used to crash every
obj_export=True call with "vmin and vmax cannot be the same value".
"""
import logging
import os

import numpy as np
import pytest

from voxcity.exporter.obj import grid_to_obj


def _materials(path):
    with open(path) as fh:
        return [ln.split()[1] for ln in fh if ln.startswith("usemtl")]


def _kd(mtl_path):
    with open(mtl_path) as fh:
        return [ln.split()[1:] for ln in fh if ln.startswith("Kd")]


@pytest.fixture
def voxlog():
    records = []

    class H(logging.Handler):
        def emit(self, record):
            records.append(record)

    lg = logging.getLogger("voxcity")
    h = H(level=logging.WARNING)
    lg.addHandler(h)
    yield records
    lg.removeHandler(h)


@pytest.mark.parametrize("vmin,vmax", [(None, None), (0.5, 0.5), (0.0, None)])
def test_uniform_map_exports_with_lowest_colour(tmp_path, voxlog, vmin, vmax):
    values = np.full((4, 5), 0.0 if vmin == 0.0 else 0.5)
    values[0, 0] = np.nan
    grid_to_obj(values, np.zeros((4, 5)), str(tmp_path), "u", 2.0, 1.5,
                colormap_name="viridis", num_colors=10, vmin=vmin, vmax=vmax,
                allow_degenerate_range=True)
    obj = tmp_path / "u.obj"
    assert obj.exists() and os.path.getsize(obj) > 0
    assert len(set(_materials(obj))) == 1
    import matplotlib.pyplot as plt
    lowest = plt.get_cmap("viridis", 10)(0.0)[:3]
    (kd,) = _kd(tmp_path / "u.mtl")
    assert np.allclose([float(x) for x in kd], lowest, atol=1 / 255 + 1e-6)
    assert any("vmin == vmax" in r.getMessage() for r in voxlog)


@pytest.mark.parametrize("vmin,vmax", [(None, None), (0.5, 0.5)])
def test_default_still_raises(tmp_path, vmin, vmax):
    with pytest.raises(ValueError, match="vmin and vmax"):
        grid_to_obj(np.full((3, 3), 0.5), np.zeros((3, 3)), str(tmp_path), "r", 2.0, 1.5,
                    vmin=vmin, vmax=vmax)


@pytest.mark.parametrize("allow", [False, True])
def test_normal_range_unchanged(tmp_path, voxlog, allow):
    values = np.linspace(0, 1, 20).reshape(4, 5)
    grid_to_obj(values, np.zeros((4, 5)), str(tmp_path), "n", 2.0, 1.5,
                colormap_name="viridis", num_colors=10, vmin=0.0, vmax=1.0,
                allow_degenerate_range=allow)
    assert len(set(_materials(tmp_path / "n.obj"))) == 10
    assert not any("vmin == vmax" in r.getMessage() for r in voxlog)


def test_cpu_direct_irradiance_obj_export_with_zero_dni(tmp_path):
    from tests.conftest import make_city
    from voxcity.simulator.solar.radiation import get_direct_solar_irradiance_map
    city = make_city(shape=(6, 6, 6), meshsize=2.0)
    city.voxels.classes[:, :, 0] = 1
    out = get_direct_solar_irradiance_map(
        city, 180.0, -5.0, 0.0, obj_export=True, output_directory=str(tmp_path))
    assert np.nanmax(out) == 0.0
    assert (tmp_path / "direct_solar_irradiance.obj").exists()


@pytest.mark.gpu
def test_gpu_direct_irradiance_obj_export_at_night(tmp_path):
    pytest.importorskip("taichi")
    from tests.conftest import make_city
    from voxcity.simulator_gpu.solar.integration.ground import get_direct_solar_irradiance_map
    city = make_city(shape=(6, 6, 6), meshsize=2.0)
    city.voxels.classes[:, :, 0] = 1
    out = get_direct_solar_irradiance_map(
        city, 180.0, -5.0, 800.0, obj_export=True, output_directory=str(tmp_path))
    assert np.nanmax(out) == 0.0
    assert any(f.endswith(".obj") for f in os.listdir(tmp_path))
