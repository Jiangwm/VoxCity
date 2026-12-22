# 0138 GeoPackage 加载缺少路径时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V138

## 背景与问题

`extract_building_heights_from_geotiff` 在路径为 `None` 时已经抛出 `ValueError`（ADR 0137）。公开函数 `get_gdf_from_gpkg` 仍直接把路径交给 `gpd.read_file`。传入 `None` 时抛出 `DataSourceError: None: No such file or directory`。

实测：有效 GeoPackage 仍能加载。缺失文件仍抛出 `DataSourceError`。`rectangle_vertices` 为 `None` 时仍能加载，因为该参数目前未使用。已有测试覆盖有效加载，这次保持该行为。

## 决策

- 路径为 `None` 时，抛出 `ValueError`，说明必须是路径。
- 有效 GeoPackage、缺失文件，以及 `rectangle_vertices=None`，行为不变。

## 后果

- 调用方可以用与互补 GeoTIFF 提取相同的方式捕获缺路径错误。
- 已有 GeoPackage 加载结果不变。
