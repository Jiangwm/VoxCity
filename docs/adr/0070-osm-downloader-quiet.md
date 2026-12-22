# 0070 OpenStreetMap 下载器兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V70

## 背景与问题

V59 和 V60 让 CLI `-q` 和生成入口的 `quiet=True` 关掉进度打印。pipeline 自己的 “Downloading tree data from OpenStreetMap...” 已经看 `quiet`。

下载器里还有三处无条件 `print`：

1. `load_land_cover_gdf_from_osm` 打印 `Fetching data from Overpass API...` 和 `Converting data to GeoJSON format...`。
2. `load_tree_gdf_from_osm` 在下载到树木后打印 `Downloaded N individual trees and M tree polygons from OSM`。空结果会提前返回，所以空下载测不到这行。

实测：`get_canopy_height_grid(..., "OpenStreetMap", quiet=True)` 在 Overpass 返回一棵树时仍打印树木计数；`get_land_cover_grid(..., "OpenStreetMap", quiet=True)` 仍打印 Overpass 获取和 GeoJSON 转换。V59 的测试把 `load_tree_gdf_from_osm` 换成了空表，因此没看到下载器自己的打印。

## 决策

- 两个 OSM 下载器增加 `quiet=False`。`quiet=True` 时不打印上述进度。
- `get_land_cover_grid`、`get_canopy_height_grid` 和 `OSMCanopyStrategy` 把已有的 `quiet` 传下去。
- `quiet` 不进入下载缓存键。同一矩形先安静下载、再默认下载，仍命中同一条缓存。

默认值不变：不传 `quiet` 时，打印与改前相同。

## 后果

- `quiet=True` 的 OSM 土地覆盖和树冠生成不再被下载器进度打断。
- 直接调用下载器的代码默认仍看到原来的进度行。
