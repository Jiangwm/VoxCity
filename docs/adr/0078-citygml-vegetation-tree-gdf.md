# 0078 CityGML 植被写入树木编辑器 extras

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V78

## 背景与问题

`get_voxcity_CityGML` 用 CityGML 植被表生成树冠。树木编辑器 `edit_tree` 从 `city.extras['tree_gdf']` 读取现有树木，并要求 `tree_id`、`top_height`、`bottom_height`、`crown_diameter`。CityGML 植被表只有 `height` 和 `vegetation_id`。

V66 和 V67 只在非 Static 树冠来源时写入 OSM 或 GeoDataFrame 树木表。Static CityGML 路径不调用 `get_canopy_height_grid`，因此即使植被已经生成树冠，extras 也没有 `tree_gdf`。

实测：模拟一棵 15 m 的 CityGML 植被后，`get_voxcity_CityGML(..., canopy_height_source="Static")` 的树冠最大值是 15 m，但 extras 键里没有 `tree_gdf`。

## 决策

- 把 CityGML 植被表转换成树木编辑器列：`top_height` 取 `height`，`bottom_height` 取 `height * trunk_height_ratio`，多边形 `crown_diameter` 为 0，点为 `height * 0.6`，`tree_id` 为从 1 开始的整数。
- Static 或其他树冠来源下，只要本次读到了植被，就把转换后的表写入 `city.extras['tree_gdf']`。
- 若同时有 OSM 或 GeoDataFrame 树木表，两张表合并后写入。
- 没有植被时，Static 路径仍不写入该键，避免沿用上一次 OSM 下载的结果。

## 后果

- 用 CityGML 植被生成的模型，树木编辑器能看到这些植被，高度与树冠网格一致。
- 没有植被的 Static CityGML 模型行为不变。
