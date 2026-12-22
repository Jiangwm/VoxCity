# 0088 文件下载成功和重试日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V88

## 背景与问题

Microsoft 建筑轮廓下载会调用 `download_file` 拉取索引 CSV 和瓦片。成功后它记录：

```
File downloaded successfully and saved as ...
```

重试前还会记录等待时间。V73 已经关掉 `Downloading geojson files`，但没有把 `quiet` 传给 `download_file`。实测：模拟成功下载 gzip 建筑瓦片后，`get_mbfp_gdf(..., quiet=True)` 和 `get_building_height_grid(..., "Microsoft Building Footprints", quiet=True)` 仍写出上述成功日志。

## 决策

- `download_file` 增加 `quiet=False`。`quiet=True` 时不写重试等待和下载成功进度。
- `get_geojson_links` 和 `get_mbfp_gdf` 把已有的 `quiet` 传给 `download_file`。
- 单次下载失败的警告仍记录。

默认值不变：不传 `quiet` 时，仍记录原来的重试和成功日志。

## 后果

- `quiet=True` 的 Microsoft 建筑下载不再漏出文件下载成功日志。
- 直接调用 `download_file` 时，也可以用 `quiet=True` 关掉这些进度日志。
