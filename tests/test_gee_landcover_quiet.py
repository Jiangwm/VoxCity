"""V81 (ADR 0081): GEE land-cover exporters honor quiet."""
from types import SimpleNamespace

import numpy as np

import voxcity.downloader.gee as gee
import voxcity.generator.grids as grids


RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


class _Info:
    def __init__(self, value):
        self.value = value

    def getInfo(self):
        return self.value


class _Date:
    def format(self, *_args, **_kwargs):
        return _Info("2024-01-02")

    def get(self, _key):
        return _Info(2024)


class _Image:
    def clip(self, *_args, **_kwargs):
        return self

    def select(self, *_args, **_kwargs):
        return self

    def visualize(self, *_args, **_kwargs):
        return self

    def remap(self, *_args, **_kwargs):
        return self

    def get(self, _key):
        return _Info(1)

    def date(self):
        return _Date()

    def set(self, *_args, **_kwargs):
        return self


class _Collection:
    def __init__(self, count=1):
        self._count = count

    def filterBounds(self, *_args, **_kwargs):
        return self

    def filterDate(self, *_args, **_kwargs):
        return self

    def size(self):
        return _Info(self._count)

    def sort(self, *_args, **_kwargs):
        return self

    def first(self):
        return _Image()

    def map(self, *_args, **_kwargs):
        return self

    def mosaic(self):
        return _Image()


def _install_fake_ee(monkeypatch, count=1):
    fake_ee = SimpleNamespace(
        ImageCollection=lambda *_a, **_k: _Collection(count),
        Image=lambda *_a, **_k: _Image(),
        Date=lambda *_a, **_k: _Date(),
        Geometry=SimpleNamespace(Polygon=lambda coords: coords),
    )

    def _export(_image, filename, **_kwargs):
        with open(filename, "wb") as handle:
            handle.write(b"fake-tif")

    monkeypatch.setattr(gee, "ee", fake_ee)
    monkeypatch.setattr(gee, "geemap", SimpleNamespace(ee_export_image=_export))
    monkeypatch.setattr(gee, "initialize_earth_engine", lambda **_k: None)


def test_dynamic_world_quiet_skips_progress_prints(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    path = tmp_path / "dw.tif"
    gee.save_geotiff_dynamic_world_v1(object(), str(path), quiet=True)
    out = capsys.readouterr().out
    assert path.exists()
    assert "No date specified" not in out
    assert "Colored GeoTIFF saved" not in out
    assert "Image date:" not in out


def test_dynamic_world_default_still_prints_progress(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    path = tmp_path / "dw.tif"
    gee.save_geotiff_dynamic_world_v1(object(), str(path))
    out = capsys.readouterr().out
    assert "No date specified. Using the latest available image from 2024-01-02." in out
    assert f"Colored GeoTIFF saved to: {path}" in out
    assert "Image date: 2024-01-02" in out


def test_dynamic_world_quiet_still_prints_missing_coverage(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch, count=0)
    gee.save_geotiff_dynamic_world_v1(object(), str(tmp_path / "dw.tif"), quiet=True)
    assert "No Dynamic World images found for the specified ROI." in capsys.readouterr().out


def test_esri_quiet_skips_progress_prints(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    path = tmp_path / "esri.tif"
    gee.save_geotiff_esri_landcover(object(), str(path), quiet=True)
    out = capsys.readouterr().out
    assert path.exists()
    assert "No date specified" not in out
    assert "Colored GeoTIFF saved" not in out
    assert "Image date:" not in out


def test_esri_default_still_prints_progress(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    path = tmp_path / "esri.tif"
    gee.save_geotiff_esri_landcover(object(), str(path))
    out = capsys.readouterr().out
    assert "No date specified. Using the latest available image from 2024." in out
    assert f"Colored GeoTIFF saved to: {path}" in out
    assert "Image date: 2024" in out


def test_esa_quiet_skips_saved_print(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    path = tmp_path / "esa.tif"
    gee.save_geotiff_esa_land_cover(object(), str(path), quiet=True)
    assert path.exists()
    assert "Colored GeoTIFF saved" not in capsys.readouterr().out


def test_esa_default_still_prints_saved(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    path = tmp_path / "esa.tif"
    gee.save_geotiff_esa_land_cover(object(), str(path))
    assert f"Colored GeoTIFF saved to: {path}" in capsys.readouterr().out


def test_land_cover_grid_dynamic_world_quiet_skips_progress(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    monkeypatch.setattr(gee, "get_roi", lambda *_a, **_k: object())
    monkeypatch.setattr(
        grids, "create_land_cover_grid_from_geotiff_polygon",
        lambda *_a, **_k: np.full((4, 4), "Water", dtype=object),
    )
    grids.get_land_cover_grid(
        RECT, 50.0, "Dynamic World V1", str(tmp_path),
        gridvis=False, quiet=True, print_class_info=False)
    out = capsys.readouterr().out
    assert "No date specified" not in out
    assert "Colored GeoTIFF saved" not in out


def test_land_cover_grid_esri_quiet_skips_progress(monkeypatch, tmp_path, capsys):
    _install_fake_ee(monkeypatch)
    monkeypatch.setattr(gee, "get_roi", lambda *_a, **_k: object())
    monkeypatch.setattr(
        grids, "create_land_cover_grid_from_geotiff_polygon",
        lambda *_a, **_k: np.full((4, 4), "Water", dtype=object),
    )
    grids.get_land_cover_grid(
        RECT, 50.0, "ESRI 10m Annual Land Cover", str(tmp_path),
        gridvis=False, quiet=True, print_class_info=False)
    out = capsys.readouterr().out
    assert "No date specified" not in out
    assert "Colored GeoTIFF saved" not in out
