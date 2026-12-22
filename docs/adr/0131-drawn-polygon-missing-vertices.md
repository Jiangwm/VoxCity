# 0131 绘制多边形选建筑缺少 vertices 时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V131

## 背景与问题

`filter_buildings` 在要素缺少几何时已经抛出 `ValueError`（ADR 0129）。公开函数 `get_buildings_in_drawn_polygon` 仍直接读取 `polygon_data['vertices']`。绘制多边形没有 `vertices` 键时抛出 `KeyError: 'vertices'`。列表里出现 `None` 时抛出 `TypeError: 'NoneType' object is not subscriptable`。

实测：带 `vertices` 的绘制多边形仍能选出建筑。空列表和 `None` 仍返回空列表。已有测试要求空绘制多边形返回空列表，这次保持该行为。

## 决策

- 绘制多边形为 `None`，或不是带 `vertices` 的映射时，抛出 `ValueError`，说明必须有 `vertices`。
- 带 `vertices` 的绘制多边形、空列表，以及 `None` 输入，查询结果不变。

## 后果

- 调用方可以用与其他几何入口相同的方式捕获缺顶点错误。
- 已有绘制多边形选建筑结果不变。
