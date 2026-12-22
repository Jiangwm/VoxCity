# 0135 绘制多边形取顶点缺少字段时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V135

## 背景与问题

`get_buildings_in_drawn_polygon` 在绘制多边形缺少 `vertices` 时已经抛出 `ValueError`（ADR 0131）。公开函数 `get_polygon_vertices` 仍直接读取 `polygon["vertices"]` 和 `polygon["id"]`。缺少 `vertices` 时抛出 `KeyError: 'vertices'`。按 id 查找且缺少 `id` 时抛出 `KeyError: 'id'`。列表里出现 `None` 时抛出 `TypeError`。

实测：带 `id` 和 `vertices` 的绘制多边形仍能取出顶点。空列表和 `None` 仍返回空列表。未知 id 仍返回空列表。

## 决策

- 绘制多边形为 `None`，或不是带 `vertices` 的映射时，抛出 `ValueError`，说明必须有 `vertices`。
- 按 id 查找且绘制多边形没有 `id` 时，抛出 `ValueError`，说明必须有 `id`。
- 有效绘制多边形、空列表、`None` 输入，以及未知 id，结果不变。

## 后果

- 调用方可以用与绘制多边形选建筑相同的方式捕获缺顶点错误。
- 已有绘制多边形取顶点结果不变。
