# 0049 CityGML 路径兑现 voxel_dtype 与 max_voxel_ram_mb

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V49

## 背景与问题

`get_voxcity` 经 `VoxCityPipeline.run` 构造 `Voxelizer` 时会传入 `voxel_dtype` 和 `max_voxel_ram_mb`。`get_voxcity_CityGML` 自己构造 `Voxelizer`，却只用了 `meshsize`、`land_cover_source` 和 `trunk_height_ratio`。

这两个键都在 `_KNOWN_GENERATOR_KWARGS` 里，所以未知参数警告也不会响。调用方对 CityGML 传入 `max_voxel_ram_mb=0.0001` 仍会分配网格；传入 `voxel_dtype=np.int16` 仍得到 `int8`。`generate_combined` 也没有收到 `print_class_info`，无法关掉体素类别说明。

V47 刚让 `max_voxel_ram_mb` 在体素化器里真正生效，CityGML 入口却还没把这个上限传进去。

## 决策

CityGML 路径按 pipeline 同样的方式读取 `voxel_dtype`（默认 `int8`）、`max_voxel_ram_mb` 和 `print_class_info`（默认 `True`），再交给 `Voxelizer` / `generate_combined`。

## 后果

- CityGML 与栅格入口在这三项上行为一致。
- 未传这些参数时，默认 dtype、无内存上限、打印类别说明，与改前相同。
