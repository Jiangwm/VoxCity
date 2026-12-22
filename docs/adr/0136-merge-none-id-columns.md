# 0136 建筑表合并缺少 ID 列列表时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V136

## 背景与问题

`merge_gdfs_with_id_conflict_resolution` 在输入表缺少几何列时已经抛出 `ValueError`（ADR 0126）。该函数仍直接遍历 `id_columns`。传入 `None` 时抛出 `TypeError: 'NoneType' object is not iterable`。

实测：默认 ID 列和自定义 ID 列仍能合并。空 ID 列列表仍按无冲突处理合并。已有测试覆盖有效合并，这次保持该行为。

## 决策

- `id_columns` 为 `None` 时，抛出 `ValueError`，说明必须是列表。
- 默认 ID 列、自定义 ID 列，以及空列表，合并结果不变。

## 后果

- 调用方可以用与其他列表入口相同的方式捕获缺列表错误。
- 已有建筑表合并结果不变。
