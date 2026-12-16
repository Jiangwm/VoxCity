"""Mesh extraction failures are logged as warnings, not only printed (ADR 0027)."""
import logging

import matplotlib

matplotlib.use("Agg")

import geopandas as gpd  # noqa: E402
import pytest  # noqa: E402
from shapely.geometry import box  # noqa: E402

from tests.conftest import make_city  # noqa: E402
from tests.test_untested_entry_points import _scene  # noqa: E402


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.records = []

    def emit(self, record):
        self.records.append(record)


@pytest.fixture
def captured():
    h = _Capture()
    lg = logging.getLogger("voxcity")
    lg.addHandler(h)
    try:
        yield h.records
    finally:
        lg.removeHandler(h)


def _boom(*a, **k):
    raise RuntimeError("mesh boom")


def _city():
    v, ids = _scene()
    city = make_city(shape=v.shape, meshsize=2.0)
    city.voxels.classes = v
    city.buildings.ids = ids
    return city


GDF = gpd.GeoDataFrame({"id": [7, 3]}, geometry=[box(0, 0, 1, 1), box(2, 2, 3, 3)])


def _assert_logged(records):
    hits = [r for r in records if "mesh extraction failed" in r.getMessage()]
    assert hits and hits[0].exc_info and "mesh boom" in str(hits[0].exc_info[1])


def test_cpu_surface_view_factor_logs_mesh_failure(monkeypatch, captured):
    import voxcity.geoprocessor.mesh as mesh_mod
    from voxcity.simulator.visibility import view

    monkeypatch.setattr(mesh_mod, "create_voxel_mesh", _boom)
    assert view.get_surface_view_factor(_city()) is None
    _assert_logged(captured)


def test_cpu_surface_landmark_logs_mesh_failure(monkeypatch, captured):
    from voxcity.simulator.visibility import landmark

    monkeypatch.setattr(landmark, "create_voxel_mesh", _boom)
    assert landmark.get_surface_landmark_visibility(_city(), GDF, landmark_building_ids=[7]) == (None, None)
    _assert_logged(captured)


@pytest.mark.gpu
def test_gpu_surface_view_factor_logs_mesh_failure(monkeypatch, captured):
    import voxcity.geoprocessor.mesh as mesh_mod
    from voxcity.simulator_gpu.visibility import integration as gi

    monkeypatch.setattr(mesh_mod, "create_voxel_mesh", _boom)
    monkeypatch.setattr(gi, "create_voxel_mesh", _boom, raising=False)
    assert gi.get_surface_view_factor(_city()) is None
    _assert_logged(captured)


def test_success_path_has_no_mesh_warning(captured):
    from voxcity.simulator.visibility import landmark

    landmark.get_surface_landmark_visibility(_city(), GDF, landmark_building_ids=[7])
    assert not [r for r in captured if "mesh" in r.getMessage()]
