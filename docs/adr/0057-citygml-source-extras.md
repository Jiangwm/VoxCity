# 0057 CityGML extras 补上与 pipeline 相同的来源字段

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V57

## 背景与问题

`VoxCityPipeline.run` 会把 `building_source`、`dem_source`、`canopy_height_source` 写进 `city.extras` 顶层。`NetCDFExporter` 直接读 `extras['building_source']` 和 `extras['dem_source']`，缺省写成空字符串。CLI 的 `voxcity info` 在没有 `selected_sources` 时也会回退读这些顶层键。

ADR 0054 之后，CityGML 模型有了 `selected_sources`，但顶层仍然没有这三个键。实测一次 `dem_source="Flat"` 的 CityGML 生成：

- `extras['building_source']`、`extras['dem_source']`、`extras['canopy_height_source']` 都是 `None`
- 导出的 NetCDF 里 `building_source` 和 `dem_source` 是空字符串
- `land_cover_source` 本来就在顶层，所以这一项是对的

## 决策

- CityGML 在写入 `selected_sources` 的同时，把 `building_source='CityGML'`、`canopy_height_source`、`dem_source` 写到 extras 顶层。
- `land_cover_source` 的既有顶层写入保持不变。
- 不改 NetCDF 导出器的读取方式。

## 后果

- CityGML 模型的 NetCDF 属性能带上建筑来源和 DEM 来源。
- 只读顶层 extras 的调用方与 raster pipeline 的字段对齐。
