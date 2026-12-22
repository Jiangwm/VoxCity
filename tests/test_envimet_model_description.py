"""V44 (ADR 0044): ENVI-met honours model_description; unknown kwargs warn."""
import ast
import warnings
from pathlib import Path

import pytest

from tests._envimet_helpers import make_minimal_city_with_trees
from tests.kwargs_harvest import harvest
from voxcity.exporter.envimet import (
    EnvimetExporter,
    create_xml_content,
    export_inx,
    generate_edb_file,
)

SRC = Path(__file__).resolve().parents[1] / "src"
MOD = "voxcity.exporter.envimet"
ENTRIES = ("create_xml_content", "export_inx", "generate_edb_file")


def _const(func):
    return "_" + func.upper() + "_KWARGS"


def _module_tree():
    return ast.parse((SRC / "voxcity" / "exporter" / "envimet.py").read_text(encoding="utf-8"))


def _const_value(func):
    for node in _module_tree().body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == _const(func)):
            call = node.value
            assert isinstance(call, ast.Call) and call.func.id == "frozenset"
            return set(ast.literal_eval(call.args[0]))
    raise AssertionError(f"{_const(func)} missing")


def _msgs(records):
    return [str(w.message) for w in records if "unknown keyword argument" in str(w.message)]


def _inx_text(path):
    return Path(path).read_text(encoding="utf-8")


@pytest.fixture
def city():
    return make_minimal_city_with_trees()


@pytest.fixture(autouse=True)
def _offline_location(monkeypatch):
    monkeypatch.setattr(
        "voxcity.exporter.envimet.get_city_country_name_from_rectangle",
        lambda _rect: "Test City/ Test Country",
    )
    monkeypatch.setattr(
        "voxcity.exporter.envimet.get_timezone_info",
        lambda _rect: ("UTC+00:00", "0.00000"),
    )


@pytest.mark.parametrize("func", ENTRIES)
def test_known_set_matches_forwarding_chain(func):
    keys, opaque, unresolved = harvest(MOD, func)
    assert opaque == [], "kwargs used in a way the harvest cannot follow; review ADR 0044"
    assert unresolved == []
    assert _const_value(func) == keys


@pytest.mark.parametrize("func", ENTRIES)
def test_check_runs_before_kwargs_are_touched(func):
    fn = next(n for n in _module_tree().body if isinstance(n, ast.FunctionDef) and n.name == func)
    body = fn.body[1:] if isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) else fn.body
    first = body[0]
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call)
    call = first.value
    assert call.func.id == "warn_unknown_kwargs"
    assert call.args[0].value == func
    assert call.args[1].id == fn.args.kwarg.arg
    assert call.args[2].id == _const(func)


def test_documented_model_description_lands_in_inx(city, tmp_path):
    export_inx(
        city, str(tmp_path), "voxcity",
        generate_plant_db=False,
        author_name="Ada",
        model_description="generated with voxcity",
    )
    text = _inx_text(tmp_path / "voxcity.INX")
    assert "generated with voxcity" in text
    assert "[Enter model description]" not in text
    assert "Ada" in text


def test_legacy_misspelling_still_lands_in_inx(city, tmp_path):
    export_inx(
        city, str(tmp_path), "voxcity",
        generate_plant_db=False,
        model_desctiption="legacy spelling",
    )
    assert "legacy spelling" in _inx_text(tmp_path / "voxcity.INX")


def test_documented_name_wins_over_legacy_misspelling(city, tmp_path):
    export_inx(
        city, str(tmp_path), "voxcity",
        generate_plant_db=False,
        model_description="documented",
        model_desctiption="legacy",
    )
    text = _inx_text(tmp_path / "voxcity.INX")
    assert "documented" in text
    assert "legacy" not in text


def test_default_placeholder_is_correctly_spelled(city, tmp_path):
    export_inx(city, str(tmp_path), "voxcity", generate_plant_db=False)
    text = _inx_text(tmp_path / "voxcity.INX")
    assert "[Enter model description]" in text
    assert "desctription" not in text


def test_export_inx_typo_warns_with_hint(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        export_inx(
            city, str(tmp_path), "voxcity",
            generate_plant_db=False,
            model_descriptoin="nope",
        )
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "export_inx() got an unknown keyword argument 'model_descriptoin'" in msgs[0]
    assert "Did you mean 'model_description'?" in msgs[0]
    w = next(w for w in rec if "unknown keyword" in str(w.message))
    assert w.category is UserWarning
    assert Path(w.filename).name == Path(__file__).name
    # the typo is ignored, so the default placeholder remains
    assert "[Enter model description]" in _inx_text(tmp_path / "voxcity.INX")


def test_known_keys_do_not_warn(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        export_inx(
            city, str(tmp_path), "voxcity",
            generate_plant_db=False,
            author_name="Ada",
            model_description="ok",
            domain_building_max_height_ratio=2,
            useTelescoping_grid=True,
            verticalStretch=20,
            min_grids_Z=20,
            lad=1.0,
        )
    assert _msgs(rec) == []


def test_export_inx_forwards_without_double_warning(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        export_inx(
            city, str(tmp_path), "voxcity",
            generate_plant_db=False,
            totally_unknown_option=1,
        )
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert msgs[0].startswith("export_inx()")


def test_adapter_warns_on_unknown_kwarg(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        EnvimetExporter().export(
            city, str(tmp_path), "voxcity",
            generate_plant_db=False,
            author_nme="Ada",
        )
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "EnvimetExporter.export() got an unknown keyword argument 'author_nme'" in msgs[0]
    assert "Did you mean 'author_name'?" in msgs[0]


def test_generate_edb_file_typo_warns(tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        generate_edb_file(output_dir=str(tmp_path), leaf_area_density=1.0)
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "generate_edb_file() got an unknown keyword argument 'leaf_area_density'" in msgs[0]
    assert (tmp_path / "projectdatabase.edb").exists()


def test_create_xml_content_direct_call_warns():
    import numpy as np
    grid = np.zeros((2, 2))
    ids = np.zeros((2, 2), dtype=int)
    veg = np.array([["", ""], ["", ""]], dtype=object)
    rect = [(0.0, 0.0), (0.0, 0.01), (0.01, 0.01), (0.01, 0.0)]
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        xml = create_xml_content(
            grid, ids, veg, veg, grid, grid, 2.0, rect,
            model_description="direct",
            bogus_xml_option=True,
        )
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "create_xml_content() got an unknown keyword argument 'bogus_xml_option'" in msgs[0]
    assert "direct" in xml
