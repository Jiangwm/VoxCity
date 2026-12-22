# 0072 空的 OpenStreetMap 土地覆盖保留 class 列

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V72

## 背景与问题

`load_land_cover_gdf_from_osm` 用收集到的 properties 建 GeoDataFrame。Overpass 没有返回可分类要素时，properties 为空，结果只有 `geometry` 列。

`create_land_cover_grid_from_gdf_polygon` 接着读 `gdf['class']`。实测：模拟空 Overpass 响应后，`get_land_cover_grid(..., "OpenStreetMap")` 抛出 `KeyError: 'class'`。同一区域没有树木时，树木下载器会返回带完整列的空表，土地覆盖没有这样做。

空结果本来就不会写入下载缓存，所以每次空下载都会走到这条崩溃路径。

## 决策

- 没有可写入的土地覆盖要素时，返回带 `class` 和 `geometry` 列的空 GeoDataFrame，CRS 仍为 EPSG:4326。
- 栅格化逻辑不变：空表没有类别，整幅网格使用默认类 `Developed space`。

## 后果

- 矩形内没有 OSM 土地覆盖要素时，生成得到默认类网格，而不是 `KeyError`。
- 有要素时的返回列和分类不变。
