# 0106 土地覆盖表缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V106

## 背景与问题

建筑栅格化在缺少几何列时已经抛出 `ValueError`（ADR 0105）。土地覆盖栅格化在缺 `class` 列时也会抛出 `ValueError`（ADR 0104），但表里有 `class`、没有几何列时，仍会在读取 `gdf.geometry` 处失败。

实测：只有 `class` 列的 GeoDataFrame 调用 `create_land_cover_grid_from_gdf_polygon` 得到 `AttributeError: 'DataFrame' object has no attribute 'geometry'`。只有 `class` 列的空表目前会跳过几何读取，返回默认类网格。带几何列的表仍能栅格化出 `Tree`。带 `class` 和几何列的空表仍返回默认类 `Developed space`。

## 决策

- 土地覆盖表没有可用几何列时，抛出 `ValueError`，说明必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，包括空表，行为不变。缺 `class` 列时仍先报缺 `class`。

## 后果

- 调用方可以用与建筑栅格化相同的方式捕获缺几何错误。
- 已有带几何列的土地覆盖栅格化结果不变。
