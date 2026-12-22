# 0081 Earth Engine 土地覆盖导出兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V81

## 背景与问题

`get_land_cover_grid(..., quiet=True)` 已经压住生成器自己的进度日志，但 Dynamic World 和 ESRI 土地覆盖仍走 `save_geotiff_dynamic_world_v1` / `save_geotiff_esri_landcover`。这两个函数无条件打印选用日期和 `Colored GeoTIFF saved to: ...`。

实测：用假的 Earth Engine 对象跑 `get_land_cover_grid(..., "Dynamic World V1", quiet=True)`，标准输出仍有：

```
No date specified. Using the latest available image from 2024-01-02.
Colored GeoTIFF saved to: .../land_cover.tif
Image date: 2024-01-02
```

ESRI 路径同样漏出日期和保存路径。公开的 `save_geotiff_esa_land_cover` 也会打印保存路径；生成器现在改从 AWS 读 ESA WorldCover，但这个导出函数仍可被直接调用。

## 决策

- 上述三个导出函数增加 `quiet=False`。`quiet=True` 时不打印日期选择和保存成功信息。
- 集合为空、指定年份没有影像，这类无覆盖提示仍打印。
- `get_land_cover_grid` 把已有的 `quiet` 传给 Dynamic World 和 ESRI 导出。

默认值不变：不传 `quiet` 时，仍打印原来的日期和保存路径。

## 后果

- `quiet=True` 的 Dynamic World / ESRI 土地覆盖生成不再漏出导出进度。
- 直接调用这三个导出函数时，也可以用 `quiet=True` 关掉进度打印。
