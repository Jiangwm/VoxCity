# 0085 GeoPackage 打开日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V85

## 背景与问题

本地建筑、互补建筑和树木表都可以从 GeoPackage 读取。`get_gdf_from_gpkg` 每次都会记录：

```
Opening GPKG file: ...
```

实测：写好一份建筑 GeoPackage 后，`get_building_height_grid(..., "Local file", quiet=True)` 仍写出这行 INFO。CityGML 互补本地文件和树木 `tree_gdf_path` 走同一个读取函数。

## 决策

- `get_gdf_from_gpkg` 增加 `quiet=False`。`quiet=True` 时不写打开文件的进度日志。
- `get_building_height_grid`、`get_canopy_height_grid` 和 CityGML 互补本地文件把已有的 `quiet` 传下去。

默认值不变：不传 `quiet` 时，仍记录原来的打开日志。

## 后果

- `quiet=True` 的本地 GeoPackage 建筑、互补建筑和树木读取不再漏出打开日志。
- 直接调用 `get_gdf_from_gpkg` 时，也可以用 `quiet=True` 关掉这行日志。
