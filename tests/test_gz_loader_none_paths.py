"""V133 (ADR 0133): gzipped GeoJSON loader requires a path list."""
import gzip
import json

import geopandas as gpd
import pytest

from voxcity.geoprocessor.io import load_gdf_from_multiple_gz


def _write_gz(path, features):
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for feature in features:
            handle.write(json.dumps(feature) + "\n")


def test_none_paths_raises_value_error():
    with pytest.raises(ValueError, match="list"):
        load_gdf_from_multiple_gz(None)


def test_none_path_item_raises_value_error():
    with pytest.raises(ValueError, match="path"):
        load_gdf_from_multiple_gz([None])


def test_empty_path_list_still_returns_empty_gdf():
    gdf = load_gdf_from_multiple_gz([])
    assert isinstance(gdf, gpd.GeoDataFrame)
    assert len(gdf) == 0
    assert "geometry" in gdf.columns
    assert gdf.crs.to_epsg() == 4326


def test_valid_gz_file_still_loads(tmp_path):
    gz_file = tmp_path / "buildings.gz"
    _write_gz(
        gz_file,
        [{
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [0, 0]},
            "properties": {"height": 10},
        }],
    )
    gdf = load_gdf_from_multiple_gz([str(gz_file)])
    assert len(gdf) == 1
    assert gdf.iloc[0]["height"] == 10
