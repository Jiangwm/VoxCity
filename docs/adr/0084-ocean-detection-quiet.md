# 0084 海洋检测进度日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V84

## 背景与问题

OpenStreetMap 土地覆盖默认 `detect_ocean=True`。栅格化在把默认地类改成水体后，会记录：

```
Ocean detection: 36 cells (44.4%) classified as 'Water'
```

`get_land_cover_grid(..., quiet=True)` 已经不写自己的生成进度，但没有把 `quiet` 传给 `create_land_cover_grid_from_gdf_polygon`。实测：模拟岸线多边形只覆盖矩形西半边后，安静的 OSM 土地覆盖仍写出这行 INFO。开阔海域那条同类日志也一样。

已有的安静测试把 `detect_ocean` 关掉了，所以没看到这条泄漏。

## 决策

- `create_land_cover_grid_from_gdf_polygon` 增加 `quiet=False`。`quiet=True` 时不写上述两条海洋检测进度。
- `get_land_cover_grid` 在 OSM 路径把已有的 `quiet` 传下去。
- 岸线查询失败、栅格化失败这类警告仍记录。

默认值不变：不传 `quiet` 时，仍记录原来的海洋检测进度。

## 后果

- `quiet=True` 的 OSM 土地覆盖在检测到海洋时不再漏出进度日志。
- 直接调用栅格化函数时，也可以用 `quiet=True` 关掉这两条日志。
