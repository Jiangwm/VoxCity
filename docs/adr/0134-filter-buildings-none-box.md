# 0134 建筑 GeoJSON 过滤缺少包围盒时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V134

## 背景与问题

`filter_buildings` 在要素缺少几何时已经抛出 `ValueError`（ADR 0129）。该函数仍直接调用 `plotting_box.intersects`。传入 `None` 时抛出 `AttributeError: 'NoneType' object has no attribute 'intersects'`。

实测：有效包围盒仍能过滤建筑。空列表仍返回空列表。包围盒外的要素仍被排除。已有测试覆盖有效过滤，这次保持该行为。

## 决策

- 包围盒为 `None`，或没有 `intersects` 方法时，抛出 `ValueError`，说明必须是几何。
- 有效包围盒、空列表，以及包围盒外的要素，过滤结果不变。

## 后果

- 调用方可以用与其他几何入口相同的方式捕获缺包围盒错误。
- 已有建筑 GeoJSON 过滤结果不变。
