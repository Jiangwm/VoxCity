# 0086 互补建筑高度赋值日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V86

## 背景与问题

V83 已经让建筑栅格化在 `quiet=True` 时不再记录缺高度数量。互补高度赋值仍会写 INFO。实测：底图建筑高度为 0，互补本地 GeoPackage 给出 15 m 后，`get_building_height_grid(..., quiet=True)` 仍写出：

```
For 1 of these building footprints without height, values from the complementary source were assigned.
For 0 of these building footprints without height, no data exist in complementary data.
```

`complement_building_footprints=True` 走另一条互补函数，同样会漏出缺高度、赋值和新增轮廓统计。GeoTIFF 互补路径也有同类日志。

## 决策

- `extract_building_heights_from_gdf`、`complement_building_heights_from_gdf` 和 `extract_building_heights_from_geotiff` 增加 `quiet=False`。`quiet=True` 时不写上述赋值进度。
- `create_building_height_grid_from_gdf_polygon` 把已有的 `quiet` 传给这三条互补函数。
- 互补赋值失败时的警告仍记录。

默认值不变：不传 `quiet` 时，仍记录原来的互补高度统计。

## 后果

- `quiet=True` 的互补建筑生成不再漏出高度赋值进度。
- 直接调用这三条互补函数时，也可以用 `quiet=True` 关掉这些日志。
