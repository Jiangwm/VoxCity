"""V45 (ADR 0045): remaining exporters warn on unknown keyword arguments."""
import ast
import warnings
from pathlib import Path

import numpy as np
import pytest

from tests.conftest import make_city
from tests.kwargs_harvest import harvest
from tests.test_exporter_geotiff import RECT, MESH, _make_voxcity
from voxcity.exporter.cityles import CityLesExporter, export_cityles
from voxcity.exporter.geotiff import GeoTIFFExporter, export_geotiffs
from voxcity.exporter.magicavoxel import MagicaVoxelExporter
from voxcity.exporter.netcdf import NetCDFExporter
from voxcity.exporter.obj import OBJExporter

SRC = Path(__file__).resolve().parents[1] / "src"
HARVEST_ENTRIES = (
    ("voxcity.exporter.cityles", "export_cityles", "cityles.py"),
    ("voxcity.exporter.geotiff", "export_geotiffs", "geotiff.py"),
)


def _const(func):
    return "_" + func.upper() + "_KWARGS"


def _module_tree(filename):
    return ast.parse((SRC / "voxcity" / "exporter" / filename).read_text(encoding="utf-8"))


def _const_value(filename, func):
    for node in _module_tree(filename).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == _const(func)):
            call = node.value
            assert isinstance(call, ast.Call) and call.func.id == "frozenset"
            if not call.args:
                return set()
            return set(ast.literal_eval(call.args[0]))
    raise AssertionError(f"{_const(func)} missing")


def _msgs(records):
    return [str(w.message) for w in records if "unknown keyword argument" in str(w.message)]


@pytest.fixture
def city():
    return make_city()


@pytest.mark.parametrize("mod,func,filename", HARVEST_ENTRIES, ids=[e[1] for e in HARVEST_ENTRIES])
def test_known_set_matches_forwarding_chain(mod, func, filename):
    keys, opaque, unresolved = harvest(mod, func)
    assert opaque == [], "kwargs used in a way the harvest cannot follow; review ADR 0045"
    assert unresolved == []
    assert _const_value(filename, func) == keys


@pytest.mark.parametrize("mod,func,filename", HARVEST_ENTRIES, ids=[e[1] for e in HARVEST_ENTRIES])
def test_check_runs_before_kwargs_are_touched(mod, func, filename):
    fn = next(n for n in _module_tree(filename).body if isinstance(n, ast.FunctionDef) and n.name == func)
    body = fn.body[1:] if isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) else fn.body
    first = body[0]
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call)
    call = first.value
    assert call.func.id == "warn_unknown_kwargs"
    assert call.args[0].value == func
    assert call.args[1].id == fn.args.kwarg.arg
    assert call.args[2].id == _const(func)


def test_export_cityles_typo_warns_and_still_writes(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        export_cityles(city, output_directory=str(tmp_path), trunk_hieght_ratio=0.2)
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "export_cityles() got an unknown keyword argument 'trunk_hieght_ratio'" in msgs[0]
    assert "Did you mean" not in msgs[0]  # empty known set: no suggestion
    assert (tmp_path / "landuse.txt").exists()
    w = next(w for w in rec if "unknown keyword" in str(w.message))
    assert w.category is UserWarning
    assert Path(w.filename).name == Path(__file__).name


def test_export_cityles_named_options_do_not_warn(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        export_cityles(city, output_directory=str(tmp_path), trunk_height_ratio=0.2)
    assert _msgs(rec) == []


def test_cityles_adapter_warns_on_unknown_and_accepts_named(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        CityLesExporter().export(city, str(tmp_path), "cityles", tree_typ="default")
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "CityLesExporter.export() got an unknown keyword argument 'tree_typ'" in msgs[0]
    assert "Did you mean 'tree_type'?" in msgs[0]

    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        CityLesExporter().export(city, str(tmp_path), "cityles2", tree_type="default")
    assert _msgs(rec) == []


def test_export_geotiffs_unknown_kwarg_warns(tmp_path):
    city = _make_voxcity(RECT, MESH)
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        written = export_geotiffs(city, tmp_path, write_readme=False, nodata=-9999)
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "export_geotiffs() got an unknown keyword argument 'nodata'" in msgs[0]
    assert "land_cover" in written


def test_geotiff_adapter_accepts_layers_and_warns_on_typo(tmp_path):
    city = _make_voxcity(RECT, MESH)
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        GeoTIFFExporter().export(
            city, str(tmp_path), "city",
            layers=("dem",), write_readme=False,
        )
    assert _msgs(rec) == []

    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        GeoTIFFExporter().export(
            city, str(tmp_path), "city2",
            write_readme=False, layer=("dem",),
        )
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "GeoTIFFExporter.export() got an unknown keyword argument 'layer'" in msgs[0]
    assert "Did you mean 'layers'?" in msgs[0]


def test_netcdf_adapter_warns_on_unknown_kwarg(city, tmp_path):
    city.extras["rectangle_vertices"] = [(0.0, 0.0), (0.0, 0.01)]
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        NetCDFExporter().export(city, str(tmp_path), "voxcity", extra_attr={"a": 1})
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "NetCDFExporter.export() got an unknown keyword argument 'extra_attr'" in msgs[0]
    assert "Did you mean 'extra_attrs'?" in msgs[0]
    assert (tmp_path / "voxcity.nc").exists()


def test_magicavoxel_adapter_warns_on_unknown_kwarg(city, tmp_path):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        MagicaVoxelExporter().export(city, str(tmp_path), "chunk", voxel_colormap={})
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "MagicaVoxelExporter.export() got an unknown keyword argument 'voxel_colormap'" in msgs[0]
    assert "Did you mean 'voxel_color_map'?" in msgs[0]


def test_obj_adapter_warns_on_unknown_kwarg(city, tmp_path):
    city.voxels.classes[:] = 0
    city.voxels.classes[0, 0, 0] = 1
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        OBJExporter().export(city, str(tmp_path), "city", voxel_colors={})
    msgs = _msgs(rec)
    assert len(msgs) == 1
    assert "OBJExporter.export() got an unknown keyword argument 'voxel_colors'" in msgs[0]
    assert (tmp_path / "city.obj").exists()


def test_obj_adapter_known_color_map_is_silent(city, tmp_path):
    city.voxels.classes[:] = 0
    city.voxels.classes[0, 0, 0] = 1
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        OBJExporter().export(
            city, str(tmp_path), "city",
            voxel_color_map={0: [0, 0, 0], 1: [255, 0, 0]},
        )
    assert _msgs(rec) == []
    assert np.asarray(city.voxels.classes).shape[0] > 0
