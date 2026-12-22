# 0117 底图可视化缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V117

## 背景与问题

建筑栅格化和重叠合并在缺少几何列时已经抛出 `ValueError`（ADR 0105、ADR 0116）。公开函数 `visualize_numerical_gdf_on_basemap` 和 `visualize_point_gdf_on_basemap` 仍直接读取 CRS 或做坐标转换。表没有活动几何、也没有 `geometry` 列时，GeoPandas 抛出关于未设置活动几何列的 `AttributeError`。传入 `None` 时得到 `'NoneType' object has no attribute 'crs'` 或 `'NoneType' object has no attribute 'to_crs'`。

实测：只有 `value` 列的表调用这两个函数都会失败。空表同样缺几何时也失败。多边形表里已有 `geometry` 列但尚未设为活动几何时，底图可视化仍能画出。带几何列的多边形表和点表行为不变。带几何列的空多边形表仍能调用。

## 决策

- 输入表为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，可视化行为不变。点表缺少 CRS 时，仍按原来的方式要求先设置 CRS。

## 后果

- 调用方可以用与其他 GeoDataFrame 入口相同的方式捕获缺几何错误。
- 已有带几何列的底图可视化结果不变。
