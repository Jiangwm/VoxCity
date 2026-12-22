# 0123 路网取值缺少 value 列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V123

## 背景与问题

`vectorized_edge_values` 的文档把默认取值列写成 `value`。土地覆盖表缺 `class`、植被表缺 `height`、建筑 GeoJSON 转换缺 `height` 时，对应入口已经抛出 `ValueError`。路网取值在缺少几何列时也已抛出 `ValueError`（ADR 0119），但缺 `value` 列时仍在 `polygons_gdf[value_col]` 处抛出 `KeyError`。`get_network_values` 固定读取 `value` 列，并且会先下载路网，再进入同一处失败。

实测：只有几何列的表调用 `vectorized_edge_values` 得到 `KeyError: 'value'`。带几何列的空表同样缺 `value` 时也失败。指定 `value_col='height'` 而表里没有该列时得到 `KeyError: 'height'`。带 `value` 列的表仍算出边值 4.0。带 `value` 列的空表仍返回空字典。

## 决策

- 输入表没有所请求的取值列时，抛出 `ValueError`，说明 GeoDataFrame 必须有该列。空表也一样。
- `get_network_values` 在下载路网之前检查 `value` 列。
- 带取值列的表，包括空表，路网取值结果不变。
- 缺少几何列时，仍按 ADR 0119 先检查几何列。

## 后果

- 调用方可以用与其他缺列错误相同的方式捕获缺取值列。
- 已有带 `value` 列的路网取值结果不变。
