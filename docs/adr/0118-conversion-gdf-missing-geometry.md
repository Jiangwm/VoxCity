# 0118 建筑 GeoJSON 转换缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V118

## 背景与问题

底图可视化在缺少几何列时已经抛出 `ValueError`（ADR 0117）。公开函数 `filter_and_convert_gdf_to_geojson` 仍直接读取 CRS。表没有活动几何、也没有 `geometry` 列时，GeoPandas 抛出关于未设置活动几何列的 `AttributeError`。传入 `None` 时得到 `'NoneType' object has no attribute 'crs'`。

实测：只有 `id` 和 `height` 的表调用该函数会失败。空表同样缺几何时也失败。表里已有 `geometry` 列、CRS 为 EPSG:4326、但尚未设为活动几何时，仍能转出 1 个要素。带几何列的表和带几何列的空表行为不变。缺少 `height` 列时仍是原来的 `KeyError`。

## 决策

- 输入表为 `None`，或没有可用几何列时，抛出 `ValueError`，说明建筑 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，转换结果不变。缺少 CRS 的表仍按原来的方式要求可转换的坐标。

## 后果

- 调用方可以用与建筑栅格化相同的方式捕获缺几何错误。
- 已有带几何列的建筑 GeoJSON 转换结果不变。
