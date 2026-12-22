# 0075 空的 OpenStreetMap 建筑下载保留几何列

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V75

## 背景与问题

`load_gdf_from_openstreetmap` 在 Overpass 没有返回可建成轮廓时执行 `return gpd.GeoDataFrame()`。这个空表没有 geometry 列，也没有 CRS。

`create_building_height_grid_from_gdf_polygon` 会读 `gdf.crs` 和 `gdf.geometry`。实测：模拟空 Overpass 响应后，`get_building_height_grid(..., "OpenStreetMap")` 抛出 `AttributeError`，提示没有活动几何列。

空结果不会写入下载缓存。同一区域没有树木或土地覆盖时，对应下载器会返回带完整列的空表。

## 决策

- 没有建筑轮廓时，返回带 `id`、`height`、`min_height`、`geometry` 列的空 GeoDataFrame，CRS 为 EPSG:4326。
- 栅格化逻辑不变：没有轮廓时，建筑高度网格为全 0。

## 后果

- 矩形内没有 OSM 建筑时，生成得到空建筑网格，而不是 `AttributeError`。
- 有建筑时的返回列和处理不变。
