# 0116 建筑重叠合并缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V116

## 背景与问题

建筑栅格化在缺少几何列时已经抛出 `ValueError`（ADR 0105）。公开函数 `process_building_footprints_by_overlap` 仍直接读取几何。表没有活动几何、也没有 `geometry` 列时，读取 CRS 会得到 GeoPandas 关于未设置活动几何列的 `AttributeError`。

实测：只有 `id` 和 `height` 的表调用该函数会失败。空表同样缺几何时也失败。传入 `None` 时得到 `'NoneType' object has no attribute 'copy'`。表里已有 `geometry` 列但尚未设为活动几何时，重叠建筑的 id 仍会合并。带几何列的重叠表行为不变。

## 决策

- 输入表为 `None`，或没有可用几何列时，抛出 `ValueError`，说明建筑 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，重叠合并结果不变。

## 后果

- 调用方可以用与建筑栅格化相同的方式捕获缺几何错误。
- 已有带几何列的重叠合并结果不变。
