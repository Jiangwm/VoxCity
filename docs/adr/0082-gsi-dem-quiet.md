# 0082 GSI DEM 下载兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V82

## 背景与问题

`get_dem_grid(..., quiet=True)` 已经不写“Creating Digital Elevation Model”这类生成进度。日本区域常用的 `GSI DEM Japan` 仍走 `save_gsi_dem_as_geotiff`，成功后无条件记录：

```
GSI DEM: writing 5 m (z15) from dem5a/dem5b; 100.0% covered.
```

实测：把 GSI 瓦片请求换成固定的 200 响应后，`get_dem_grid(..., "GSI DEM Japan", quiet=True)` 仍写出这行 INFO。5 m 产品有空洞、改写整幅 10 m 表面时，也会记录另一条产品选择进度。

## 决策

- `save_gsi_dem_as_geotiff` 增加 `quiet=False`。`quiet=True` 时不写上述两条产品选择进度。
- `get_dem_grid` 在 `dem_source="GSI DEM Japan"` 时把已有的 `quiet` 传下去。
- 无瓦片覆盖时仍抛出原来的 `ValueError`。

默认值不变：不传 `quiet` 时，仍记录原来的写入进度。

## 后果

- `quiet=True` 的 GSI DEM 生成不再漏出瓦片写入进度。
- 直接调用 `save_gsi_dem_as_geotiff` 时，也可以用 `quiet=True` 关掉这两条日志。
