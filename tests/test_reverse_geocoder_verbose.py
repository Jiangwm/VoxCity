"""V64 (ADR 0064): country lookup must not print reverse_geocoder load banners."""
import warnings

import voxcity.generator.api as api
from tests.conftest import make_city
from voxcity.geoprocessor import utils as geo_utils

RECT = [(139.770, 35.646), (139.770, 35.650),
        (139.775, 35.650), (139.775, 35.646)]


def test_get_country_name_passes_verbose_false(monkeypatch):
    captured = {}

    def fake_search(coords, mode=2, verbose=True):
        captured["mode"] = mode
        captured["verbose"] = verbose
        return [{"cc": "JP"}]

    geo_utils._country_name_cache.clear()
    monkeypatch.setattr("reverse_geocoder.search", fake_search)
    name = geo_utils.get_country_name(139.6503, 35.6762)
    assert name == "Japan"
    assert captured["mode"] == 1
    assert captured["verbose"] is False


def test_get_country_name_does_not_print_loader_banner(capsys):
    geo_utils._country_name_cache.clear()
    name = geo_utils.get_country_name(139.6503, 35.6762)
    assert name == "Japan"
    assert "Loading formatted geocoded file" not in capsys.readouterr().out


class _StubPipeline:
    def __init__(self, *args, **kwargs):
        pass

    def run(self, cfg, **kwargs):
        city = make_city()
        city.extras["land_cover_source"] = "OpenStreetMap"
        city.extras["building_source"] = "OpenStreetMap"
        return city


def test_get_voxcity_quiet_does_not_print_geocoder_banner(monkeypatch, capsys):
    monkeypatch.setattr(api, "VoxCityPipeline", _StubPipeline)
    geo_utils._country_name_cache.clear()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        api.get_voxcity(
            RECT, 5.0,
            building_source="OpenStreetMap",
            land_cover_source="OpenStreetMap",
            canopy_height_source="Static",
            dem_source="Flat",
            building_complementary_source="None",
            save_voxcity_data=False,
            gridvis=False,
            quiet=True,
        )
    assert "Loading formatted geocoded file" not in capsys.readouterr().out
