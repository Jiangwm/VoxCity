# 0130 GeoJSON 转表缺少要素列表时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V130

## 背景与问题

`filter_buildings` 在输入为 `None` 时已经抛出 `ValueError`（ADR 0129）。公开函数 `geojson_to_gdf` 仍直接遍历输入。传入 `None` 时抛出 `TypeError: 'NoneType' object is not iterable`。列表里出现 `None` 要素时抛出 `AttributeError: 'NoneType' object has no attribute 'get'`。

实测：带几何的要素仍转成 1 行 GeoDataFrame。空列表仍返回空表。已有测试要求缺少几何的要素仍转成 `geometry=None` 的行，这次保持该行为。

## 决策

- 输入为 `None` 时，抛出 `ValueError`，说明 GeoJSON 必须是要素列表。
- 要素为 `None`，或不是可读取字段的映射时，抛出 `ValueError`。
- 带几何的要素、空列表，以及缺少几何的要素，转换结果不变。

## 后果

- 调用方可以用与建筑 GeoJSON 过滤相同的方式捕获缺列表错误。
- 已有 GeoJSON 转表结果不变，包括缺少几何的要素。
