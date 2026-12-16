# 0011 （否决）精确栅格化：批量计算“单元 × 建筑”相交面积

- 状态：已否决
- 日期：2026-12-16
- 里程碑：V9（实验）

## 背景

V3/V4 之后，`_process_with_geometry_intersection` 剩余开销里有约 1.5 万次逐对 `cell.intersects(polygon)` 与 `cell.intersection(polygon).area`。设想：先按同样的包围盒预筛收集全部候选对，用 `shapely.intersects` / `shapely.intersection` 两次向量化调用算完，主循环只查表；任何 GEOS 异常时整体退回原逐对路径。

## 实验

输出指纹 `2f5554bbb3a737b1` 不变。building_grid（7 次中位数，交替测两轮）：新 517 / 503 ms，旧 514 / 542 ms，差异落在噪声内。原因：GEOS 相交本身的计算量不变，省下的只是每次调用约 3 µs 的 Python 封装开销，而预筛要多遍历一次候选列表。

## 决策

不采用，代码已回退。

## 遵循的最佳实践

- 只保留明显超出噪声的性能改动；否决的实验记录在案。
