# 0089 下载缓存进度日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V89

## 背景与问题

矢量下载默认走磁盘缓存。命中缓存时记录：

```
Using cached load_gdf_from_openstreetmap result (...)
```

空结果不写入缓存时记录 `Not caching empty ...`。缓存读写失败也走 INFO。`quiet` 已经从缓存键里排除，但缓存包装器没有根据它关掉这些日志。OpenStreetMap 建筑和 GBA 加载函数也还没有 `quiet` 参数，生成器无法把安静标志传进去。

实测：模拟一座 OSM 建筑后，第二次 `get_building_height_grid(..., "OpenStreetMap", quiet=True)` 仍写出缓存命中日志。空的 OSM 建筑下载在 `quiet=True` 时仍写出不缓存空结果的日志。

## 决策

- `@cached_download` 读取调用方传入的 `quiet`。`quiet=True` 时不写缓存命中、空结果不缓存、以及缓存读写失败这四条 INFO。
- `load_gdf_from_openstreetmap` 和 `load_gdf_from_gba` 增加 `quiet=False`，让缓存包装器能看到这个标志。
- 建筑网格生成和 CityGML 互补建筑把已有的 `quiet` 传给这两条加载路径。

默认值不变：不传 `quiet` 时，仍记录原来的缓存进度。

## 后果

- `quiet=True` 的重复下载和空下载不再漏出缓存进度日志。
- 直接调用带 `quiet` 的下载函数时，缓存命中也可以保持安静。
