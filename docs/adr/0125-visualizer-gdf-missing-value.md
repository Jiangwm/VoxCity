# 0125 底图可视化缺少取值列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V125

## 背景与问题

`visualize_numerical_gdf_on_basemap` 和 `visualize_point_gdf_on_basemap` 默认读取 `value` 列。路网取值和高程连接在缺少取值列时已经抛出 `ValueError`（ADR 0123、ADR 0124）。这两个可视化函数在缺少几何列时也已抛出 `ValueError`（ADR 0117），但缺取值列时仍在 `plot(column=...)` 处抛出 `KeyError`。

实测：只有几何列的多边形表调用数值可视化得到 `KeyError: 'value'`。只有几何列的点表调用点可视化同样失败。指定 `value_name='height'` 而表里没有该列时得到 `KeyError: 'height'`。带几何列的空表如果也没有取值列，当前会画出空图。带 `value` 列的表，包括空表，仍能完成绘图。

## 决策

- 输入表没有所请求的取值列时，抛出 `ValueError`，说明 GeoDataFrame 必须有该列。空表也一样。
- 带取值列的表，包括空表，可视化行为不变。
- 缺少几何列时，仍按 ADR 0117 先检查几何列。

## 后果

- 调用方可以用与其他缺列错误相同的方式捕获缺取值列。
- 已有带取值列的底图可视化结果不变。
