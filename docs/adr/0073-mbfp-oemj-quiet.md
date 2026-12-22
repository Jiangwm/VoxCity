# 0073 Microsoft 建筑轮廓和 OpenEarthMapJapan 下载兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V73

## 背景与问题

V70 和 V71 让 OpenStreetMap 与 CityGML 下载器看 `quiet`。另外两条生成路径仍无条件打印进度：

1. `get_mbfp_gdf` 打印 `Downloading geojson files`。实测：`get_building_height_grid(..., "Microsoft Building Footprints", quiet=True)` 仍打出这行。
2. `download_tiles` 打印 `Downloading tiles`。实测：`get_land_cover_grid(..., "OpenEarthMapJapan", quiet=True)` 在瓦片请求被模拟为 404 时仍打出这行。成功路径还会打印合成尺寸和 GeoTIFF 保存路径。

## 决策

- `get_mbfp_gdf` 增加 `quiet=False`。`quiet=True` 时不打印下载进度。某个角点找不到覆盖文件时，仍打印 `No matching row found.`
- OEMJ 的 `download_tiles`、`compose_image` 和 `save_oemj_as_geotiff` 增加 `quiet=False`。进度和成功保存行在 `quiet=True` 时不打印。瓦片失败仍打印。
- `get_building_height_grid`、互补建筑下载和 `get_land_cover_grid` 把已有的 `quiet` 传下去。CityGML 互补 Microsoft 建筑轮廓同样传入 `quiet`。
- `quiet` 已从下载缓存键排除，安静下载和默认下载仍共用同一条缓存。

默认值不变：不传 `quiet` 时，打印与改前相同。

## 后果

- `quiet=True` 的 Microsoft 建筑轮廓和 OpenEarthMapJapan 土地覆盖生成不再被下载进度打断。
- 直接调用这些下载函数的代码默认仍看到原来的进度行。
