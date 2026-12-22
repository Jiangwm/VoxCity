# 0119 路网取值缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V119

## 背景与问题

建筑 GeoJSON 转换在缺少几何列时已经抛出 `ValueError`（ADR 0118）。公开函数 `vectorized_edge_values` 仍直接读取多边形表的 CRS。表没有活动几何、也没有 `geometry` 列时，GeoPandas 抛出关于未设置活动几何列的 `AttributeError`。传入 `None` 时得到 `'NoneType' object has no attribute 'crs'`。`get_network_values` 在下载路网之前也会读取这张表的 CRS，因此同样会失败。

实测：只有 `value` 列的表调用 `vectorized_edge_values` 会失败。表里已有 `geometry` 列、CRS 为 EPSG:4326、但尚未设为活动几何时，相交边的取值仍是 4。带几何列的表行为不变。

## 决策

- `vectorized_edge_values` 和 `get_network_values` 在输入表为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。
- `get_network_values` 在下载路网之前做这项检查。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，路网取值结果不变。

## 后果

- 调用方可以用与其他 GeoDataFrame 入口相同的方式捕获缺几何错误。
- 已有带几何列的路网取值结果不变。
