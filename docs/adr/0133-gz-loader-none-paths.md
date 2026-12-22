# 0133 压缩 GeoJSON 加载缺少路径列表时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V133

## 背景与问题

`geojson_to_gdf` 在输入为 `None` 时已经抛出 `ValueError`（ADR 0130）。公开函数 `load_gdf_from_multiple_gz` 仍直接遍历 `file_paths`。传入 `None` 时抛出 `TypeError: 'NoneType' object is not iterable`。列表里出现 `None` 路径时抛出 `TypeError: filename must be a str or bytes object, or a file`。

实测：空列表仍返回带 `geometry` 列的空表。有效 gzip 文件仍能加载。缺失文件仍抛出 `FileNotFoundError`。已有测试覆盖有效加载，这次保持该行为。

## 决策

- 路径列表为 `None` 时，抛出 `ValueError`，说明必须是路径列表。
- 列表中的路径为 `None` 时，抛出 `ValueError`，说明必须是路径。
- 空列表、有效 gzip 文件，以及缺失文件的 `FileNotFoundError`，行为不变。

## 后果

- 调用方可以用与 GeoJSON 转表相同的方式捕获缺路径错误。
- 已有压缩 GeoJSON 加载结果不变。
