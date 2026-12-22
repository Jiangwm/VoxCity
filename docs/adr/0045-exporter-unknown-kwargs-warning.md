# 0045 其余导出器对未知关键字参数发出警告

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V45

## 背景与问题

ADR 0044 处理了 ENVI-met。其余导出入口仍会静默丢掉拼错的关键字：

- `export_cityles(**kwargs)` 的文档写着 “for compatibility”，函数体却从不读取这些键。
- `export_geotiffs(**kwargs)` 同样收下后丢弃；真正生效的是具名参数 `layers` / `write_readme`。
- `CityLesExporter`、`GeoTIFFExporter`、`NetCDFExporter`、`MagicaVoxelExporter`、`OBJExporter` 的 `export(..., **kwargs)` 只读取其中一部分键，其余被忽略。例如把 `voxel_color_map` 写成 `voxel_colormap` 时，MagicaVoxel 会悄悄改用默认色表。

`PalmExporter` 把 kwargs 转给签名固定的 `export_palm`，未知键本来就会 `TypeError`，不在本次范围内。

## 决策

- 与 ADR 0034–0044 相同：只警告、不抛错；`UserWarning` 指向调用方；直接调用方属于 `voxcity.*` 时跳过。
- `export_cityles` 与 `export_geotiffs` 的已知集合为空，并用 AST harvest 防漂移。
- 适配器方法无法被当前 harvest 当作模块级函数分析，已知集合按它们实际转发/读取的键手写：CityLES 为 `export_cityles` 的可选具名参数；GeoTIFF 为 `layers` / `write_readme`；NetCDF 为 `extra_attrs` / `engine`；MagicaVoxel 与 OBJ 为 `voxel_color_map`。
- 适配器自己检查一次，因为转到内部函数后会被 skip_internal_callers 跳过。

## 后果

- 拼错的导出选项会得到警告，导出仍按忽略该键继续，保持兼容。
- 现有测试若传入未知键，会出现新的 `UserWarning`，但不会失败。
