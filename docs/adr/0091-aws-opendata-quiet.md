# 0091 AWS Open Data 无瓦片进度日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V91

## 背景与问题

ESA WorldCover、CHMv2、Copernicus DEM 和 USGS 3DEP 10m 在没有覆盖瓦片时，会记录：

```
ESA WorldCover: no tiles cover this area (or the bucket is unreachable)
```

随后生成器再发出回退警告。回退警告属于覆盖缺失，可以保留。无瓦片 INFO 是进度日志，但这些读取函数没有 `quiet`，生成器也无法把安静标志传进去。

实测：把瓦片探测打成空列表后，`get_land_cover_grid(..., "ESA WorldCover", quiet=True)`、`get_canopy_height_grid(..., "High Resolution 1m Global Canopy Height Maps v2", quiet=True)` 和 `get_dem_grid(..., "COPERNICUS", quiet=True)` 仍写出上述无瓦片日志。

## 决策

- `fetch_esa_worldcover`、`fetch_chmv2_canopy_height`、`fetch_copernicus_dem` 和 `fetch_usgs_3dep_10m` 增加 `quiet=False`。`quiet=True` 时不写无瓦片进度日志。
- 土地覆盖、冠层和 DEM 网格生成把已有的 `quiet` 传下去。
- 覆盖缺失后的回退警告仍保留。

默认值不变：不传 `quiet` 时，仍记录原来的无瓦片进度。

## 后果

- `quiet=True` 的 AWS Open Data 读取在没有覆盖瓦片时，不再漏出无瓦片进度日志。
- 直接调用这些读取函数时，也可以用 `quiet=True` 关掉这条日志。
