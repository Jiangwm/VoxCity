# 0077 建筑数据源无覆盖时返回空建筑网格

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V77

## 背景与问题

`load_gdf_from_eubucco` 在目标区域不在 EUBUCCO 国家列表里时返回 `None`。`load_gdf_from_gba` 在没有可下载瓦片、瓦片读不出、或矩形内没有建筑时也返回 `None`。两个加载器的文档都写明了这个返回值。

`get_building_height_grid` 把加载结果直接交给 `create_building_height_grid_from_gdf_polygon`。栅格化会读 `gdf.geometry`。实测：把 EUBUCCO 或 GBA 加载器换成返回 `None` 后，`get_building_height_grid` 抛出 `AttributeError: 'NoneType' object has no attribute 'geometry'`。

互补源为 `None` 时，栅格化已经跳过互补表。OSM 空下载在 V75 之后返回带几何列的空表。

## 决策

- 向量建筑源加载结果为 `None` 时，`get_building_height_grid` 改用带 `id`、`height`、`min_height`、`geometry` 列的空 GeoDataFrame，CRS 为 EPSG:4326。
- 加载器本身的返回值不变，CityGML 互补路径继续用 `gdf_comp is not None` 判断。
- 有建筑时的栅格化不变。

## 后果

- EUBUCCO 或 GBA 在矩形内没有数据时，生成得到空建筑网格，而不是 `AttributeError`。
- 互补 GBA 没有覆盖时，基础建筑表仍按原样栅格化。
