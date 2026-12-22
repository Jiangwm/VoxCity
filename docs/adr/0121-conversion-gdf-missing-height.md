# 0121 建筑 GeoJSON 转换缺少 height 列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V121

## 背景与问题

`filter_and_convert_gdf_to_geojson` 的文档要求输入表带有 `height` 列。植被栅格化在缺少 `height` 时已经抛出 `ValueError`。土地覆盖表缺 `class` 时也抛出 `ValueError`（ADR 0104）。该转换函数在缺少几何列时已抛出 `ValueError`（ADR 0118），但缺 `height` 时仍在 `gdf['height']` 处抛出 `KeyError: 'height'`。

实测：只有 `id` 和几何列的表调用该函数得到 `KeyError: 'height'`。带几何列的空表同样缺 `height` 时也失败。带 `height` 列的表仍能转出 1 个要素。带 `height` 列的空表仍返回空列表。

## 决策

- 输入表没有 `height` 列时，抛出 `ValueError`，说明建筑 GeoDataFrame 必须有 `height` 列。空表也一样。
- 带 `height` 列的表，包括空表，转换结果不变。
- 缺少几何列时，仍按 ADR 0118 先检查几何列。

## 后果

- 调用方可以用与植被栅格化相同的方式捕获缺高度列错误。
- 已有带 `height` 列的建筑 GeoJSON 转换结果不变。
