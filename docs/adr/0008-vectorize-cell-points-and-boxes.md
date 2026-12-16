# 0008 植被/地形栅格化与网格导出：批量构造点和矩形

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V6

## 背景

以下函数都按网格单元逐个构造 shapely 对象，或逐行回填结果。2 km × 2 km、5 m 网格（约 16 万个单元）时：

| 函数 | 用时 | 主要开销 |
|---|---|---|
| `create_vegetation_height_grid_from_gdf_polygon` | 2755 ms | 每个单元一个 `Point`；`joined_agg.iterrows()` 回填 |
| `create_dem_grid_from_gdf_polygon` | 987 ms | 每个单元一个 `Point`；逐行回填 |
| `grid_to_geodataframe` + `grid_to_point_geodataframe` | 2477 ms | 每个单元一个 `box` / `Point` |

## 决策

- `_cell_center_points`：用 `shapely.points(lons, lats)` 一次生成全部单元中心点。
- 植被网格回填：`groupby` 后索引唯一，直接按“高度非 NaN”的掩码做数组赋值。
- 地形网格回填：`sjoin_nearest` 遇到等距的多个最近点会给同一单元返回多行，原循环是“后写覆盖先写”。现在先用 `index.duplicated(keep='last')` 显式保留最后一行，再一次赋值，规则不变。
- `_boxes`：按 `shapely.geometry.box(ccw=True)` 的角点顺序 `(maxx,miny),(maxx,maxy),(minx,maxy),(minx,miny)` 组装坐标数组，用 `shapely.polygons` 一次生成，环的坐标逐位相同。

## 结果（5 次中位数，输出指纹不变）

| 负载 | 之前 | 之后 | 倍数 |
|---|---|---|---|
| veg_grid | 2755 ms | 91 ms | 约 30 倍 |
| dem_grid | 987 ms | 330 ms | 约 3 倍 |
| grid_to_gdf | 2477 ms | 311 ms | 约 8 倍 |

## 遵循的最佳实践

- shapely 2 官方建议：批量几何用向量化构造函数（`shapely.points`、`shapely.polygons`），不要在 Python 循环里逐个建对象。
- 避免 `iterrows`，改用列数组与布尔掩码赋值。
- 差分测试：旧实现原样放进测试，覆盖旋转网格、NaN 与整数高度、等距重复匹配（确认会产生重复行）、退化网格形状。

## 后果

- 地形网格剩余时间主要在 `sjoin_nearest`（STRtree 最近邻查询）和坐标投影，属于必要计算。
