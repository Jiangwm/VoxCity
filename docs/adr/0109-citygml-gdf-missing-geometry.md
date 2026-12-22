# 0109 CityGML 表缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V109

## 背景与问题

公开栅格化和 `update_voxcity` 在缺少几何列时已经抛出 `ValueError`（ADR 0105 至 ADR 0108）。`get_voxcity_CityGML` 在重投影之前会调用 `_ensure_gdf_geometry`。加载结果没有活动几何、也没有 `geometry` 列时，这个辅助函数把 GeoPandas 的 `AttributeError` 继续抛出。

实测：分别把缺几何列的建筑表、地形表、植被表交给 CityGML 生成，都会因没有活动几何而失败。表里已有 `geometry` 列但尚未设为活动几何时，仍能生成建筑高度 10、地形 3、冠层 8。带几何列的三张表行为相同。

## 决策

- `_ensure_gdf_geometry` 在输入为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。
- 表里已有 `geometry` 列但尚未设为活动几何时，仍把它设为活动几何。
- 带几何列的 CityGML 建筑、地形和植被表行为不变。加载器返回 `None` 的空建筑和缺失地形仍按 ADR 0098、ADR 0097 处理。

## 后果

- 调用方可以用与公开栅格化函数相同的方式捕获 CityGML 缺几何错误。
- 已有带几何列的 CityGML 生成结果不变。
