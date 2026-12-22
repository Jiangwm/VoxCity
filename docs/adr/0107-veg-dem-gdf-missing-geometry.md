# 0107 植被和地形表缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V107

## 背景与问题

建筑和土地覆盖栅格化在缺少几何列时已经抛出 `ValueError`（ADR 0105、ADR 0106）。植被高度栅格化和地形栅格化共用 `_ensure_active_geometry`。表里没有活动几何、也没有 `geometry` 列时，这个辅助函数把 GeoPandas 的 `AttributeError` 继续抛出。植被表传入 `None` 时，得到 `'NoneType' object has no attribute 'columns'`。

实测：只有 `height` 的植被表、只有 `elevation` 的地形表，都会因没有活动几何而失败。带几何列的植被表仍栅格化出高度 8。带几何列的地形表仍栅格化出高程 3。空地形表即使没有几何列，仍按 ADR 0097 返回平坦 DEM，因为空表在几何检查之前就返回。

## 决策

- `_ensure_active_geometry` 在输入为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。
- 表里已有 `geometry` 列但尚未设为活动几何时，仍把它设为活动几何。
- 带几何列的植被表和地形表行为不变。空地形表和 `None` 地形仍返回平坦 DEM。

## 后果

- 调用方可以用与建筑、土地覆盖栅格化相同的方式捕获缺几何错误。
- 已有带几何列的植被和地形栅格化结果不变。
