"""V63 (ADR 0063): generator quiet=True silences the default HDF5 save print."""
import warnings

import numpy as np

import voxcity.generator.api as api
from tests.conftest import make_city

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


class _StubPipeline:
    def __init__(self, *args, **kwargs):
        pass

    def run(self, cfg, **kwargs):
        city = make_city()
        city.extras["land_cover_source"] = "OpenStreetMap"
        city.extras["building_source"] = "OpenStreetMap"
        return city


def _call_get_voxcity(monkeypatch, tmp_path, *, quiet):
    monkeypatch.setattr(api, "VoxCityPipeline", _StubPipeline)
    save_path = str(tmp_path / "city.h5")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        api.get_voxcity(
            RECT, 5.0,
            building_source="OpenStreetMap",
            land_cover_source="OpenStreetMap",
            canopy_height_source="Static",
            dem_source="Flat",
            building_complementary_source="None",
            save_voxcity_data=True,
            save_path=save_path,
            gridvis=False,
            quiet=quiet,
        )
    return save_path


def test_get_voxcity_quiet_skips_save_print(monkeypatch, tmp_path, capsys):
    save_path = _call_get_voxcity(monkeypatch, tmp_path, quiet=True)
    captured = capsys.readouterr()
    assert "VoxCity results saved to" not in captured.out
    assert save_path


def test_get_voxcity_default_save_still_prints(monkeypatch, tmp_path, capsys):
    save_path = _call_get_voxcity(monkeypatch, tmp_path, quiet=False)
    captured = capsys.readouterr()
    assert f"VoxCity results saved to {save_path}" in captured.out


def _empty_min_height_grid(shape):
    grid = np.empty(shape, dtype=object)
    for index in np.ndindex(shape):
        grid[index] = []
    return grid


def _stub_citygml(monkeypatch):
    shape = (4, 4)
    monkeypatch.setattr(api, "load_buid_dem_veg_from_citygml",
                        lambda **kwargs: (None, None, None))
    monkeypatch.setattr(api, "get_land_cover_grid",
                        lambda *a, **k: np.full(shape, 10))
    monkeypatch.setattr(
        api, "create_building_height_grid_from_gdf_polygon",
        lambda *a, **k: (np.zeros(shape), _empty_min_height_grid(shape),
                         np.zeros(shape, dtype=int), None),
    )
    monkeypatch.setattr(api, "create_dem_grid_from_gdf_polygon",
                        lambda *a, **k: np.zeros(shape))


def test_citygml_quiet_skips_save_print(monkeypatch, tmp_path, capsys):
    _stub_citygml(monkeypatch)
    save_path = str(tmp_path / "citygml.h5")
    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=True, save_path=save_path,
        dem_source="Flat", quiet=True)
    assert "VoxCity results saved to" not in capsys.readouterr().out


def test_citygml_default_save_still_prints(monkeypatch, tmp_path, capsys):
    _stub_citygml(monkeypatch)
    save_path = str(tmp_path / "citygml.h5")
    api.get_voxcity_CityGML(
        RECT, "OpenStreetMap", "Static", 5.0, citygml_path="unused.gml",
        gridvis=False, save_voxcity_data=True, save_path=save_path,
        dem_source="Flat", quiet=False)
    assert f"VoxCity results saved to {save_path}" in capsys.readouterr().out
