# 0108 更新模型时缺少几何列给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V108

## 背景与问题

建筑、土地覆盖、植被和地形栅格化在缺少几何列时已经抛出 `ValueError`（ADR 0105 至 ADR 0107）。`update_voxcity` 在把建筑表或树木表交给这些栅格化函数之前，会先调用自己的 `_ensure_active_geometry`。表里没有活动几何、也没有 `geometry` 列时，这个辅助函数把 GeoPandas 的 `AttributeError` 继续抛出。

实测：只有 `id` 和 `height` 的建筑表、只有树高字段的树木表，调用 `update_voxcity` 都会因没有活动几何而失败。表里已有 `geometry` 列但尚未设为活动几何时，建筑更新仍能写出高度 10。带几何列的树木表仍能写出冠层高度 8。

## 决策

- `update_voxcity` 的 `_ensure_active_geometry` 在输入为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。
- 表里已有 `geometry` 列但尚未设为活动几何时，仍把它设为活动几何。
- 带几何列的建筑表和树木表行为不变。

## 后果

- 调用方可以用与公开栅格化函数相同的方式捕获缺几何错误。
- 已有带几何列的 `update_voxcity` 更新结果不变。
