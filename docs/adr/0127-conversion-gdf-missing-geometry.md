# 0127 通用 GeoJSON 转换缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V127

## 背景与问题

`filter_and_convert_gdf_to_geojson` 在缺少几何列时已经抛出 `ValueError`（ADR 0118）。公开函数 `gdf_to_geojson_dicts` 仍直接把表转成记录。没有几何列时，每条记录都没有 `geometry`，函数返回 `geometry=None` 的要素。传入 `None` 时得到 `'NoneType' object has no attribute 'to_dict'`。

实测：只有 `id` 和 `height` 的表转出 1 个要素，几何为 `None`。没有几何列的空表返回空列表。带几何列的表仍转出多边形要素。表里已有 `geometry` 列但尚未设为活动几何时，转换结果仍带多边形。

## 决策

- 输入为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，包括空表，转换结果不变。行内几何为 `None` 的表仍转出 `geometry=None` 的要素。

## 后果

- 调用方可以用与其他 GeoDataFrame 转换入口相同的方式捕获缺几何错误。
- 已有带几何列的通用 GeoJSON 转换结果不变。
