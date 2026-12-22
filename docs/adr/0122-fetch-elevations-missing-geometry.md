# 0122 高程空间连接缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V122

## 背景与问题

路网取值在缺少几何列时已经抛出 `ValueError`（ADR 0119）。公开函数 `fetch_elevations_for_points` 仍直接对点表和 DEM 表做最近邻连接。点表没有活动几何、也没有 `geometry` 列时，GeoPandas 抛出关于未设置活动几何列的 `AttributeError`。DEM 表没有几何列时得到 `KeyError: "['geometry'] not in index"`。传入 `None` 时，点表得到 `ValueError: 'left_df' should be GeoDataFrame`，DEM 表得到 `TypeError`。

实测：只有 `id` 列的点表，或只有 `value` 列的 DEM 表，调用该函数都会失败。表里已有 `geometry` 列、CRS 为 EPSG:3857、但尚未设为活动几何时，连接后的高程仍是 100。带几何列的表行为不变。带几何列的空点表仍返回 0 行。

## 决策

- 点表或 DEM 表为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，包括空点表，连接结果不变。

## 后果

- 调用方可以用与其他 GeoDataFrame 入口相同的方式捕获缺几何错误。
- 已有带几何列的高程连接结果不变。
