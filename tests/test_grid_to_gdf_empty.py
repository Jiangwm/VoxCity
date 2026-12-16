"""Empty grids return an empty GeoDataFrame instead of ZeroDivisionError (ADR 0023)."""
import numpy as np
import pytest

from voxcity.geoprocessor.raster.export import grid_to_geodataframe, grid_to_point_geodataframe

RECT = [(139.0, 35.0), (139.0, 35.01), (139.01, 35.01), (139.01, 35.0)]


@pytest.mark.parametrize("fn", [grid_to_geodataframe, grid_to_point_geodataframe])
@pytest.mark.parametrize("shape", [(0, 0), (0, 5), (5, 0)])
def test_empty_grid_returns_empty_gdf(fn, shape):
    gdf = fn(np.zeros(shape), RECT, 5.0)
    assert len(gdf) == 0
    assert list(gdf.columns) == ["geometry", "value"]
    assert gdf.crs.to_epsg() == 4326


@pytest.mark.parametrize("fn", [grid_to_geodataframe, grid_to_point_geodataframe])
def test_nonempty_grid_unchanged_columns(fn):
    gdf = fn(np.arange(6.0).reshape(2, 3), RECT, 5.0)
    assert len(gdf) == 6 and list(gdf.columns) == ["geometry", "value"]
    assert gdf["value"].tolist() == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
