# 0115 互补高度提取缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V115

## 背景与问题

建筑栅格化在缺少几何列时已经抛出 `ValueError`（ADR 0105）。互补高度函数 `extract_building_heights_from_gdf`、`complement_building_heights_from_gdf` 和 `extract_building_heights_from_geotiff` 仍直接读取几何。主表或参考表没有活动几何、也没有 `geometry` 列时，得到 `'Series' object has no attribute 'geometry'`，或 GeoPandas 关于未设置活动几何列的 `AttributeError`。

实测：主表只有 `id` 和 `height` 时，`extract_building_heights_from_gdf` 失败。参考表同样缺几何时也失败。`complement_building_heights_from_gdf` 得到关于 CRS 的 `AttributeError`。`extract_building_heights_from_geotiff` 在打开栅格之后才因缺几何失败。表里已有 `geometry` 列但尚未设为活动几何时，重叠建筑的缺失高度仍被补成 12 m。

## 决策

- 三个互补高度函数在任一输入表为 `None`，或没有可用几何列时，抛出 `ValueError`，说明建筑 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，互补高度结果不变。
- GeoTIFF 路径在打开栅格之前检查几何列，缺几何时不再先报文件错误。

## 后果

- 调用方可以用与建筑栅格化相同的方式捕获缺几何错误。
- 已有带几何列的互补高度结果不变。
