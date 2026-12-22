# 0054 CityGML 在保存 HDF5 之前写入 selected_sources

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V54

## 背景与问题

`get_voxcity` 在 ADR 0052 之后，会在默认保存前把 `extras['selected_sources']` 写进模型。`update_voxcity` 重建建筑网格时读取其中的 `building_complement_height`，缺省才退回 10 m。CLI 的 `voxcity info` 也优先打印这份来源。

`get_voxcity_CityGML` 同样默认 `save_voxcity_data=True`，但 extras 里从未写入 `selected_sources`。实测一次带 `building_complement_height=15` 的 CityGML 生成：返回对象和默认保存看到的 extras 都没有这个键。重新加载后，互补高度会按 10 m 处理。

CityGML 路径已经把 `land_cover_source` 写在 extras 顶层，`update_voxcity` 仍能找到地表覆盖来源。缺的是互补高度和与 `get_voxcity` 对齐的来源记录。

## 决策

- 在形状规范化之后、默认保存之前写入 `selected_sources`。
- `building_source` 记为 `CityGML`，其余字段与 `get_voxcity` 相同：互补来源、地表覆盖、树冠、DEM、`building_complement_height`。
- 关闭保存时，返回对象同样带上这份 extras。

## 后果

- CityGML 默认保存的 HDF5 带有 `selected_sources`，重新加载后 `update_voxcity` 能读到原来的互补高度。
- `voxcity info` 对 CityGML 文件能打印实际使用的来源。
