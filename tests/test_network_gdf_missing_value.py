"""V123 (ADR 0123): network polygon tables require a value column."""
import geopandas as gpd
import networkx as nx
import pytest
from shapely.geometry import LineString, box

from voxcity.geoprocessor.network import get_network_values, vectorized_edge_values


POLY = box(139.7705, 35.6465, 139.7735, 35.6495)
RECT = [
    (139.770, 35.646),
    (139.770, 35.650),
    (139.775, 35.650),
    (139.775, 35.646),
]


def _graph():
    graph = nx.MultiDiGraph()
    graph.add_node(1, x=139.771, y=35.647)
    graph.add_node(2, x=139.773, y=35.649)
    graph.add_edge(
        1,
        2,
        0,
        geometry=LineString([(139.771, 35.647), (139.773, 35.649)]),
    )
    return graph


def _polygon_gdf():
    return gpd.GeoDataFrame(
        {"value": [4.0], "geometry": [POLY]},
        geometry="geometry",
        crs="EPSG:4326",
    )


def test_missing_value_raises_value_error():
    gdf = gpd.GeoDataFrame({"geometry": [POLY]}, geometry="geometry", crs="EPSG:4326")
    with pytest.raises(ValueError, match="value"):
        vectorized_edge_values(_graph(), gdf)


def test_empty_table_without_value_raises_value_error():
    gdf = gpd.GeoDataFrame({"geometry": []}, geometry="geometry", crs="EPSG:4326")
    with pytest.raises(ValueError, match="value"):
        vectorized_edge_values(_graph(), gdf)


def test_custom_value_col_missing_raises_value_error():
    with pytest.raises(ValueError, match="height"):
        vectorized_edge_values(_graph(), _polygon_gdf(), value_col="height")


def test_get_network_values_missing_value_raises_before_download():
    gdf = gpd.GeoDataFrame({"geometry": [POLY]}, geometry="geometry", crs="EPSG:4326")
    with pytest.raises(ValueError, match="value"):
        get_network_values(gdf, rectangle_vertices=RECT, vis_graph=False)


def test_value_table_still_computes_edge_values():
    edge_values = vectorized_edge_values(_graph(), _polygon_gdf())
    assert edge_values
    assert all(value == pytest.approx(4.0) for value in edge_values.values())


def test_empty_value_table_still_returns_no_edge_values():
    gdf = gpd.GeoDataFrame(
        {"value": [], "geometry": []},
        geometry="geometry",
        crs="EPSG:4326",
    )
    assert vectorized_edge_values(_graph(), gdf) == {}
