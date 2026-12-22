# 0074 空的 Microsoft 建筑轮廓保留 height 列

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V74

## 背景与问题

`load_gdf_from_multiple_gz` 在读到要素时会补上 `height`，缺省为 0。矩形四个角都找不到覆盖文件时，文件列表为空，`GeoDataFrame.from_features([])` 只留下 `geometry`。`get_mbfp_gdf` 再写入 `id`。

`create_building_height_grid_from_gdf_polygon` 接着读 `filtered_gdf['height']`。实测：模拟四个角都没有 Microsoft 覆盖后，`get_building_height_grid(..., "Microsoft Building Footprints")` 抛出 `KeyError: 'height'`。

空结果不会写入下载缓存，所以每次空下载都会走到这条崩溃路径。

## 决策

- `get_mbfp_gdf` 在结果没有 `height` 列时补上该列，值为 0，与有文件但要素缺高度时的处理一致。
- 栅格化逻辑不变：没有轮廓时，建筑高度网格为全 0。

## 后果

- 矩形不在 Microsoft 建筑轮廓覆盖范围内时，生成得到空建筑网格，而不是 `KeyError`。
- 有轮廓时的高度处理不变。
