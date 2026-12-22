# 0137 互补 GeoTIFF 高度提取缺少路径时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V137

## 背景与问题

`extract_building_heights_from_geotiff` 在建筑表缺少几何列时已经抛出 `ValueError`（ADR 0115）。该函数仍直接把路径交给 `rasterio.open`。传入 `None` 时抛出 `TypeError: invalid path or file: None`。

实测：有效 GeoTIFF 仍能补上缺失高度。缺失文件仍抛出 `RasterioIOError`。缺几何时仍先抛出几何错误。已有测试覆盖有效提取，这次保持该行为。

## 决策

- 路径为 `None` 时，抛出 `ValueError`，说明必须是路径。
- 几何检查仍在路径检查之前。
- 有效 GeoTIFF 和缺失文件的行为不变。

## 后果

- 调用方可以用与其他路径入口相同的方式捕获缺路径错误。
- 已有互补 GeoTIFF 高度提取结果不变。
