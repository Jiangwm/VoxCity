# 0067 GeoDataFrame 树冠把树木表写入 extras

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V67

## 背景与问题

树木编辑器 `edit_tree` 从 `city.extras['tree_gdf']` 读取现有树木。栅格流水线只在 `OSMCanopyStrategy` 里保存下载到的 OSM 树木。`SourceCanopyStrategy` 虽然声明了 `tree_gdf`，但调用 `get_canopy_height_grid` 之后从不赋值。

实测：用 `canopy_height_source="GeoDataFrame"` 和一棵 12 m 的树生成模型后，树冠最大值约为 12 m，但 `get_voxcity` 的 extras 没有 `tree_gdf`。`get_voxcity_CityGML` 同样只在 OpenStreetMap 来源时写入该键（ADR 0066），GeoDataFrame 路径也会丢掉调用方传入的树木表。

## 决策

- `get_canopy_height_grid` 在 GeoDataFrame 分支记下本次使用的树木表，包括从 `tree_gdf_path` 读入的表。
- `SourceCanopyStrategy` 在生成网格后把该表存到 `self.tree_gdf`，流水线据此写入 extras。
- `get_voxcity_CityGML` 在非 Static 树冠来源时，把本次记下的树木表写入 `city.extras['tree_gdf']`。
- Static 树冠不写入该键。CityGML 的 Static 路径不调用 `get_canopy_height_grid`，因此每次 CityGML 生成开始时先清空上次记录。

## 后果

- 用自备树木表生成的模型，树木编辑器能看到这些树。
- OSM 流水线仍由 `OSMCanopyStrategy` 写入 extras，行为不变。
