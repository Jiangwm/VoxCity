# 0023 栅格转 GeoDataFrame：空网格返回空表而不是崩溃

- 状态：已采纳（修复已验证的 bug）
- 日期：2026-12-16

## 背景

V21 边界排查发现 `grid_to_geodataframe` 对形状为 (0, n) 或 (n, 0) 的网格计算 `cell_size = 跨度 / 0`，抛出 ZeroDivisionError。`grid_to_point_geodataframe` 有同样的问题。空网格是合法输入（例如裁剪后为空的区域），崩溃毫无意义。

## 决策

两个函数在 rows 或 cols 为 0 时直接返回空 GeoDataFrame：列为 geometry、value，CRS 为 EPSG:4326，与非空结果的结构一致。非空网格的路径一字未改。

同一轮记录的两个语义性边界情况只记录、不修改，因为它们需要产品层面的决定：
- DEM 采样点中有 NaN 高程时，最近邻插值会把 NaN 扩散到网格（测例 1440 个单元中 640 个）。
- 高度为 NaN 的建筑会分到 ID，但高度记为 0。

## 结果

- tests/test_grid_to_gdf_empty.py：8 个用例，修复前 6 个失败（空网格三种形状 × 两个函数）。

## 遵循的最佳实践

对退化输入返回同构的空结果（total functions / null object），而不是在深处抛出无关的算术异常。
