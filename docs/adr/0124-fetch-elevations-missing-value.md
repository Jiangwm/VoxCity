# 0124 高程空间连接缺少高程列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V124

## 背景与问题

`fetch_elevations_for_points` 的文档把默认高程列写成 `value`。路网取值在缺少取值列时已经抛出 `ValueError`（ADR 0123）。该连接在缺少几何列时也已抛出 `ValueError`（ADR 0122），但 DEM 表缺 `value` 列时仍在 `dem_gdf_3857[[elevation_col, 'geometry']]` 处抛出 `KeyError: "['value'] not in index"`。

实测：只有几何列的 DEM 表调用该函数会失败。带几何列的空 DEM 表同样缺 `value` 时也失败。指定 `elevation_col='elevation'` 而表里没有该列时得到 `KeyError: "['elevation'] not in index"`。带 `value` 列的表仍连接出高程 100。带 `value` 列的空 DEM 表仍返回缺失高程。

## 决策

- DEM 表没有所请求的高程列时，抛出 `ValueError`，说明 GeoDataFrame 必须有该列。空表也一样。
- 带高程列的表，包括空 DEM 表，连接结果不变。
- 缺少几何列时，仍按 ADR 0122 先检查几何列。

## 后果

- 调用方可以用与路网取值相同的方式捕获缺高程列错误。
- 已有带高程列的高程连接结果不变。
