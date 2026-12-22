# 0113 树木编辑器缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V113

## 背景与问题

建筑地图和编辑器在建筑表缺少几何列时已经抛出 `ValueError`（ADR 0111）。树木编辑器 `edit_tree` 仍直接读取树木行的 `geometry`，或对没有活动几何的表调用 `total_bounds`。建筑叠加层也会在 `build_building_geojson` 里读取建筑行的 `geometry`。

实测：只有树木属性、没有几何列的非空表，打开编辑器得到 `'Series' object has no attribute 'geometry'`；未给中心点时得到 GeoPandas 关于未设置活动几何列的 `AttributeError`。树木表有效、建筑表没有几何列时，同样得到 `'Series' object has no attribute 'geometry'`。表里已有 `geometry` 列但尚未设为活动几何时，编辑器仍能打开。`tree_gdf=None` 时仍按空表打开。

## 决策

- 传入的树木表或建筑表没有可用几何列时，抛出 `ValueError`，分别说明树木或建筑 GeoDataFrame 必须有几何列。空表也一样。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- `tree_gdf=None` 或没有建筑表时，编辑器仍按空表打开。
- 带几何列的表，编辑结果不变。`create_tree_editor` 走同一检查。

## 后果

- 调用方可以用与建筑编辑器相同的方式捕获缺几何错误。
- 已有带几何列的树木编辑器行为不变。
