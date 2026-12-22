# 0132 地标点查询缺少坐标对时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V132

## 背景与问题

`get_buildings_in_drawn_polygon` 在绘制多边形缺少 `vertices` 时已经抛出 `ValueError`（ADR 0131）。公开函数 `find_building_containing_point` 仍直接读取 `target_point[0]` 和 `target_point[1]`。传入 `None` 时抛出 `TypeError: 'NoneType' object is not subscriptable`。传入只有一个坐标的元组时抛出 `IndexError: tuple index out of range`。

实测：二元组或二元列表仍能选出建筑。点在建筑外时仍返回空列表。已有测试覆盖有效点查询，这次保持该行为。

## 决策

- 目标点为 `None`，或不能按位置取出两个坐标时，抛出 `ValueError`，说明必须是坐标对。
- 二元组、二元列表，以及建筑外的点，查询结果不变。

## 后果

- 调用方可以用与绘制多边形选建筑相同的方式捕获缺坐标错误。
- 已有地标点查询结果不变。
