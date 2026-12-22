# 0092 缺少 height 列的建筑轮廓按缺失高度处理

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V92

## 背景与问题

`create_building_height_grid_from_gdf_polygon` 一开始就读 `filtered_gdf['height']`，用来统计没有高度的轮廓。互补高度函数在缺列时会补上 `height=0`，但栅格化在调用它们之前就已经读了这一列。

`Local file` 和 `building_gdf` 是文档写明的自有建筑入口。GeoPackage 或 GeoDataFrame 可以只有轮廓。实测：一份没有 `height` 列的建筑 GeoPackage 交给 `get_building_height_grid(..., "Local file")` 后，抛出 `KeyError: 'height'`。同样的 GeoDataFrame 走 `building_gdf` 也会崩溃。即使传入 `building_complement_height=10`，也到不了补高度这一步。

## 决策

- 栅格化在统计缺失高度之前，如果过滤后的轮廓没有 `height` 列，就补上该列，值为 0。
- 之后的缺失高度统计、互补高度和 `complement_height` 填充保持原样。没有高度的轮廓仍然是 0，除非调用方给了互补高度。

有 `height` 列的轮廓处理不变。

## 后果

- 只有轮廓、没有高度列的本地文件和 GeoDataFrame 可以生成建筑网格，而不再 `KeyError`。
- 这些轮廓按缺失高度处理，`building_complement_height` 可以补上默认高度。
