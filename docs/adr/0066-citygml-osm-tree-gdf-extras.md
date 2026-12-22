# 0066 CityGML 的 OpenStreetMap 树冠把树木表写入 extras

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V66

## 背景与问题

栅格流水线在 `canopy_height_source="OpenStreetMap"` 时把下载到的树木表写入 `city.extras['tree_gdf']`。树木编辑器 `edit_tree` 从这份 extras 读取现有树木；没有该键时会新建一张空表。

V65 让 `get_voxcity_CityGML` 也会下载 OSM 树木并生成树冠，但 extras 仍不包含 `tree_gdf`。实测一次 CityGML + OpenStreetMap 树冠生成后，树冠最大值约为 12 m，extras 键里没有 `tree_gdf`。

## 决策

- `get_canopy_height_grid` 在 OpenStreetMap 分支记下本次下载的树木表。
- `get_voxcity_CityGML` 在树冠来源为 OpenStreetMap 时，把该表写入 `city.extras['tree_gdf']`。
- Static 或其他树冠来源不写入该键，避免沿用上一次 OSM 下载的结果。
- 流水线继续由 `OSMCanopyStrategy` 写入 extras，行为不变。

## 后果

- CityGML 模型在使用 OpenStreetMap 树冠后，树木编辑器能看到已下载的树木。
