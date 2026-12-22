# 0111 建筑地图和编辑器缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V111

## 背景与问题

地标查询在建筑表缺少几何列时已经抛出 `ValueError`（ADR 0110）。`display_buildings_and_draw_polygon` 仍直接读取每一行的 `geometry`，得到 `'Series' object has no attribute 'geometry'`。`edit_building` 在非空表上调用 `total_bounds`，得到 GeoPandas 关于未设置活动几何列的 `AttributeError`。

实测：只有 `id` 和 `height` 的非空建筑表，打开地图和编辑器都会失败。表里已有 `geometry` 列但尚未设为活动几何时，地图仍画出建筑，编辑器仍返回该表。`building_gdf=None` 时，地图和编辑器仍按空表打开。

## 决策

- 两个入口在传入的建筑表没有可用几何列时，抛出 `ValueError`，说明建筑 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- `building_gdf=None` 仍表示没有建筑表，地图和编辑器按空表打开。
- 带几何列的表，显示和编辑结果不变。

## 后果

- 调用方可以用与地标查询相同的方式捕获缺几何错误。
- 已有带几何列的建筑地图和编辑器行为不变。
