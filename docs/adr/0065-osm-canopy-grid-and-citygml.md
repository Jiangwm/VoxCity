# 0065 OpenStreetMap 树冠在网格函数和 CityGML 路径真正下载树木

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V65

## 背景与问题

`get_voxcity(..., canopy_height_source="OpenStreetMap")` 走 `OSMCanopyStrategy`，会下载 OSM 树木并栅格化。

`get_canopy_height_grid` 自己不处理 `OpenStreetMap`。V62 把它列进已知来源，避免误报未知名字，但函数随后仍去初始化 Earth Engine。离线时 Earth Engine 失败，函数退回 Static；调用方又没传 `land_cover_like`，于是得到全零网格。实测 `get_canopy_height_grid(..., "OpenStreetMap")` 返回形状 `(9, 9)`、最大值为 0。

`get_voxcity_CityGML` 对非 Static 树冠直接调用 `get_canopy_height_grid`。同一矩形、`canopy_height_source="OpenStreetMap"` 时，树木下载函数一次都没被调用，树冠最大值也是 0。

## 决策

- `get_canopy_height_grid` 在 Earth Engine 之前处理 `OpenStreetMap`：下载树木、空结果返回对应形状的零网格、否则按树木表栅格化。进度打印遵守 `quiet`。
- CityGML 继续调用 `get_canopy_height_grid`，因此同样会下载 OSM 树木。
- 流水线的 `OSMCanopyStrategy` 保持原样，包括把 `tree_gdf` 写入 extras。
- 未知树冠来源仍按 ADR 0062 抛出 `ValueError`。

## 后果

- 直接调用网格函数或走 CityGML 时，`OpenStreetMap` 树冠与 `get_voxcity` 一样来自 OSM 树木，不再静默变成空树冠。
