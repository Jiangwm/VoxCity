# 0061 未知建筑来源改为抛出 ValueError

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V61

## 背景与问题

`get_land_cover_grid` 对未知来源已经抛出 `ValueError`。建筑网格没有同样的收尾。实测：

- `get_building_height_grid(..., source="NotARealSource")` 抛出 `UnboundLocalError: gdf`
- `building_complementary_source="NotARealSource"` 抛出 `UnboundLocalError: gdf_comp`
- `Local file` 但路径不是 `.gpkg` 时，同样因为 `gdf` / `gdf_comp` 未赋值而崩溃
- 调用方传入 `building_gdf` 再配 OpenStreetMap / Overture 互补源时，`floor_height` 只在未提供 gdf 的分支里赋值，于是 `UnboundLocalError: floor_height`
- `get_voxcity_CityGML` 遇到未知互补源时把 `gdf_comp` 留成 `None`，生成继续进行，互补建筑被静默丢掉

## 决策

- 未知 `building_source`、未知 `building_complementary_source` 抛出 `ValueError`，并列出支持的来源名。
- `Local file` 缺少路径或扩展名不是 `.gpkg` 时抛出 `ValueError`。
- `floor_height` 在读取建筑数据之前统一从 kwargs 取值，默认仍是 3.0。
- CityGML 互补源走同一套校验，不再静默忽略未知名字。
- 已知来源的下载与栅格化结果不变。栅格-only 基底忽略互补源的既有行为（issue #20）不变。

## 后果

- 拼错来源会立刻得到可读的 `ValueError`。
- 传入现成建筑表再叠加 OSM 互补轮廓的调用可以跑通。
