# 0114 土地覆盖编辑器和建筑 GeoJSON 缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V114

## 背景与问题

树木编辑器在建筑表缺少几何列时已经抛出 `ValueError`（ADR 0113）。土地覆盖编辑器 `edit_landcover` 仍把 extras 里的建筑表交给 `build_building_geojson`。非空表没有活动几何、也没有 `geometry` 列时，读取每一行会得到 `'Series' object has no attribute 'geometry'`。直接调用公开的 `build_building_geojson` 也会得到同样的错误。

实测：只有 `id` 和 `height` 的非空建筑表，打开土地覆盖编辑器会失败。表里已有 `geometry` 列但尚未设为活动几何时，编辑器仍能打开，GeoJSON 仍有 1 个要素。没有建筑表时，编辑器仍能打开。空表目前仍返回空 FeatureCollection。

## 决策

- `edit_landcover` 在传入的建筑表没有可用几何列时，抛出 `ValueError`，说明建筑 GeoDataFrame 必须有几何列。空表也一样。
- `build_building_geojson` 在非空表没有可用几何列时，抛出同样的 `ValueError`。`None` 和空表仍返回空 FeatureCollection。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，编辑和 GeoJSON 结果不变。

## 后果

- 调用方可以用与其他编辑器相同的方式捕获缺几何错误。
- 已有带几何列的土地覆盖编辑和建筑 GeoJSON 行为不变。
