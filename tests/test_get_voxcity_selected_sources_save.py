"""V52 (ADR 0052): get_voxcity must persist selected_sources before saving."""
import warnings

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


def test_default_save_includes_selected_sources(monkeypatch, tmp_path):
    saved = {}

    def fake_save(path, city, quiet=False):
        saved["path"] = path
        saved["extras"] = dict(city.extras)
        saved["quiet"] = quiet

    monkeypatch.setattr(api, "VoxCityPipeline", _StubPipeline)
    monkeypatch.setattr(api, "save_voxcity", fake_save)

    save_path = str(tmp_path / "city.h5")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        city = api.get_voxcity(
            RECT, 5.0,
            building_source="OpenStreetMap",
            land_cover_source="OpenStreetMap",
            canopy_height_source="Static",
            dem_source="Flat",
            building_complementary_source="None",
            building_complement_height=15,
            save_voxcity_data=True,
            save_path=save_path,
            gridvis=False,
        )

    assert saved["path"] == save_path
    selected = saved["extras"]["selected_sources"]
    assert selected["building_complement_height"] == 15
    assert selected["land_cover_source"] == "OpenStreetMap"
    assert city.extras["selected_sources"]["building_complement_height"] == 15
    assert "rotation_angle" in saved["extras"]


def test_returned_city_still_has_selected_sources_when_save_disabled(monkeypatch):
    monkeypatch.setattr(api, "VoxCityPipeline", _StubPipeline)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        city = api.get_voxcity(
            RECT, 5.0,
            building_source="OpenStreetMap",
            land_cover_source="OpenStreetMap",
            canopy_height_source="Static",
            dem_source="Flat",
            building_complementary_source="None",
            building_complement_height=12,
            save_voxcity_data=False,
            gridvis=False,
        )
    assert city.extras["selected_sources"]["building_complement_height"] == 12
