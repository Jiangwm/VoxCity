# 0050 CityGML 路径兑现树冠建筑掩膜与 target_voxel_shape

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V50

## 背景与问题

`get_voxcity` 经 pipeline 时，默认 `mask_canopy_under_buildings=True`，把建筑格子上的树冠清零，避免屋顶被误读成树后浮在低矮建筑上方。生成结束后若传入 `target_voxel_shape`，还会 pad/crop 到目标体素尺寸。

`get_voxcity_CityGML` 这两项都没读。`mask_canopy_under_buildings` 和 `target_voxel_shape` 都在已知 kwargs 集合里，未知参数警告不会响。实测：建筑格子上仍留着 10 m 树冠；传入 `target_voxel_shape=(6, 6, 6)` 仍返回原来的 `(4, 4, 5)`。

## 决策

- CityGML 在树冠网格完成后、体素化之前，按 pipeline 同样的默认值 `True` 调用 `mask_canopy_under_buildings`。显式传 `False` 可关闭。
- 组装 `VoxCity` 之后、保存之前，按 `get_voxcity` 同样的方式处理 `target_voxel_shape` 以及 `pad_align_xy` / `allow_crop_xy` / `allow_crop_z` / `pad_values`。

默认打开掩膜会改变未传该参数的既有 CityGML 结果：建筑格子上的树冠变为 0。这与栅格入口的文档默认值一致。

## 后果

- CityGML 与 `get_voxcity` 在这两项上行为对齐。
- 依赖“CityGML 保留屋顶树冠”的调用方需要显式传 `mask_canopy_under_buildings=False`。
