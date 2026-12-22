# 0129 建筑 GeoJSON 过滤缺少几何时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V129

## 背景与问题

土地覆盖 GeoJSON 多边形在缺少几何时已经抛出 `ValueError`（ADR 0128）。公开函数 `filter_buildings` 仍直接读取 `feature['geometry']`。要素没有 `geometry` 键时抛出 `KeyError: 'geometry'`。`geometry` 为 `None` 时抛出 `TypeError`。传入 `None` 时抛出 `TypeError: 'NoneType' object is not iterable`。

实测：带有效多边形的要素仍能按包围盒过滤。空列表仍返回空列表。点数不足的无效多边形仍被跳过。

## 决策

- 输入为 `None` 时，抛出 `ValueError`，说明建筑 GeoJSON 必须是要素列表。
- 要素没有几何，或几何为 `None` 时，抛出 `ValueError`，说明必须有几何。
- 带几何的要素，包括空列表，过滤结果不变。无效多边形仍跳过。

## 后果

- 调用方可以用与其他 GeoJSON 入口相同的方式捕获缺几何错误。
- 已有带几何的建筑过滤结果不变。
