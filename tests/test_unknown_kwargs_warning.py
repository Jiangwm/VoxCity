"""V35 (ADR 0034): get_voxcity / get_voxcity_CityGML warn on unknown kwargs."""
import glob
import os
import re
import warnings

import pytest

import voxcity.generator.api as api

RECT = [(139.70, 35.65), (139.70, 35.651), (139.701, 35.651), (139.701, 35.65)]


class _Stop(Exception):
    pass


class _StubPipeline:
    def __init__(self, *a, **k):
        pass

    def run(self, *a, **k):
        raise _Stop


def _unknown_kw_warnings(records):
    return [str(w.message) for w in records if "unknown keyword argument" in str(w.message)]


def _call_get_voxcity(monkeypatch, **kwargs):
    monkeypatch.setattr(api, "VoxCityPipeline", _StubPipeline)
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        with pytest.raises(_Stop):
            api.get_voxcity(
                RECT, 2.0,
                building_source="OpenStreetMap", land_cover_source="OpenStreetMap",
                canopy_height_source="Static", dem_source="Flat",
                building_complementary_source="None", **kwargs,
            )
    return rec


def test_typo_warns_with_suggestion_and_points_at_caller(monkeypatch):
    rec = _call_get_voxcity(monkeypatch, save_voxcity=False, gridvis=False)
    msgs = _unknown_kw_warnings(rec)
    assert len(msgs) == 1
    assert "get_voxcity() got an unknown keyword argument 'save_voxcity'" in msgs[0]
    assert "Did you mean 'save_voxcity_data'?" in msgs[0]
    w = next(w for w in rec if "unknown keyword" in str(w.message))
    assert w.category is UserWarning
    assert os.path.basename(w.filename) == os.path.basename(__file__)


def test_unrelated_name_has_no_suggestion_and_each_key_warns_once(monkeypatch):
    rec = _call_get_voxcity(monkeypatch, zzz_qqq=1, another_bogus_option=2, gridvis=False)
    msgs = _unknown_kw_warnings(rec)
    assert len(msgs) == 2
    assert any("'zzz_qqq'; it is ignored." in m and "Did you mean" not in m for m in msgs)


def test_known_kwargs_do_not_warn(monkeypatch):
    known = {
        "gridvis": False, "mapvis": False, "parallel_download": False,
        "use_download_cache": False, "save_voxcity_data": False,
        "output_dir": "/tmp/x", "static_tree_height": 8.0, "dem_interpolation": True,
        "land_cover_classes": None, "trunk_height_ratio": 0.3,
    }
    rec = _call_get_voxcity(monkeypatch, **known)
    assert _unknown_kw_warnings(rec) == []


def test_helper_accepts_every_known_key():
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        api.warn_unknown_kwargs("f", dict.fromkeys(api._KNOWN_GENERATOR_KWARGS),
                                api._KNOWN_GENERATOR_KWARGS)
    assert _unknown_kw_warnings(rec) == []


def test_citygml_entry_point_warns_before_doing_any_work():
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        try:
            api.get_voxcity_CityGML(None, "OpenStreetMap", "Static", 2.0, savepath="x")
        except Exception:
            pass  # no CityGML input / optional deps; the warning comes first
    msgs = _unknown_kw_warnings(rec)
    assert msgs and msgs[0].startswith("get_voxcity_CityGML() got an unknown keyword argument 'savepath'")


_PAT = re.compile(
    r"""(?:kwargs|_options|opts)(?:\.get|\.pop|\.setdefault)\(\s*['"](\w+)['"]"""
    r"""|kwargs\[\s*['"](\w+)['"]"""
    r"""|['"](\w+)['"]\s+(?:not\s+)?in\s+(?:kwargs|\w*_options)\b"""
)


def test_known_set_covers_every_key_the_generator_reads():
    """Drift guard: a new kwargs.get("x") in voxcity.generator must be added
    to _KNOWN_GENERATOR_KWARGS, or callers passing x would get a false warning."""
    gen_dir = os.path.dirname(api.__file__)
    read = set()
    for path in glob.glob(os.path.join(gen_dir, "*.py")):
        with open(path, encoding="utf-8") as fh:
            for m in _PAT.finditer(fh.read()):
                read.add(next(g for g in m.groups() if g))
    assert len(read) > 40
    assert read <= api._KNOWN_GENERATOR_KWARGS, sorted(read - api._KNOWN_GENERATOR_KWARGS)
