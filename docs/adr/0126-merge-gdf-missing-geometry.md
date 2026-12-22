# 0126 建筑表合并缺少几何列时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V126

## 背景与问题

重叠建筑合并、建筑 GeoJSON 转换和路网取值在缺少几何列时已经抛出 `ValueError`。公开函数 `merge_gdfs_with_id_conflict_resolution` 仍直接复制输入表并按列拼接。两张表都没有几何列时，`pandas.concat` 返回普通 `DataFrame`，后续读取 `.geometry` 会失败。传入 `None` 时得到 `'NoneType' object has no attribute 'copy'`。只有一张表缺少几何列时，合并结果会给缺几何的行填上 `None`。

实测：两张只有 `id` 和 `building_id` 的表合并后类型是 `DataFrame`。带几何列的表仍合并出 2 行，几何列保持有效。表里已有 `geometry` 列但尚未设为活动几何时，合并结果仍是带几何的 GeoDataFrame。

## 决策

- 任一输入为 `None`，或没有可用几何列时，抛出 `ValueError`，说明 GeoDataFrame 必须有几何列。
- 表里已有 `geometry` 列但尚未设为活动几何时，先把它设为活动几何再继续。
- 带几何列的表，合并结果仍是 GeoDataFrame，行数和几何不变。

## 后果

- 调用方可以用与其他 GeoDataFrame 入口相同的方式捕获缺几何错误。
- 已有带几何列的建筑表合并结果不变。
