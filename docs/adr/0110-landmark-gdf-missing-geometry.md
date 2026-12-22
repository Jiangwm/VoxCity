# 0110 地标查询缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V110

## 背景与问题

建筑栅格化在缺少几何列时已经抛出 `ValueError`（ADR 0105）。地标点选 `find_building_containing_point` 和框选 `get_buildings_in_drawn_polygon` 仍直接读取每一行的 `geometry`。表里没有活动几何、也没有 `geometry` 列时，得到 `'Series' object has no attribute 'geometry'`。传入 `None` 时得到 `'NoneType' object has no attribute 'iterrows'`。

实测：只有 `id` 和 `height` 的非空建筑表，点选和框选都会失败。表里已有 `geometry` 列但尚未设为活动几何时，点选和框选仍返回 `[42]`。带几何列的空表仍返回空列表。

## 决策

- 两个地标查询在输入为 `None`，或没有可用几何列时，抛出 `ValueError`，说明建筑 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，包括空表，查询结果不变。

## 后果

- 调用方可以用与建筑栅格化相同的方式捕获缺几何错误。
- 已有带几何列的地标查询结果不变。
