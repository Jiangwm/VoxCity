# 0104 土地覆盖表缺少 class 列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V104

## 背景与问题

`create_land_cover_grid_from_gdf_polygon` 的文档要求输入表带有 `class` 列。植被表缺 `height`、地形表缺 `elevation` 时，对应栅格化已经抛出 `ValueError`。土地覆盖表缺 `class` 时，函数在读取 `gdf['class']` 处抛出 `KeyError: 'class'`。空表和 `None` 也是同样的失败。

实测：只有几何列的 GeoDataFrame 调用该函数得到 `KeyError: 'class'`。带 `class` 列的表仍能栅格化出 `Tree`。带 `class` 列的空表仍返回默认类 `Developed space`。

OpenStreetMap 加载路径总会提供 `class` 列，所以生成器主路径不受影响。直接调用公开栅格化函数的调用方会碰到这个错误。

## 决策

- 输入为 `None`，或表中没有 `class` 列时，抛出 `ValueError`，说明土地覆盖 GeoDataFrame 必须有 `class` 列。
- 带 `class` 列的表，包括空表，行为不变。

## 后果

- 调用方可以用与植被、地形栅格化相同的方式捕获缺列错误。
- 已有带 `class` 列的土地覆盖栅格化结果不变。
