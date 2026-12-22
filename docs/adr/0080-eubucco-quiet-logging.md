# 0080 EUBUCCO 下载兑现 quiet，导入时不再改全局 logging

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V80

## 背景与问题

`voxcity.downloader.eubucco` 在导入时调用 `logging.basicConfig(level=logging.INFO)`。实测：导入前根 logger 没有 handler、级别是 WARNING；导入 `voxcity.generator.grids` 之后，根 logger 多了一个 stderr handler，级别变成 INFO。这会改变整个进程的日志输出。

同一模块用根 logger 写进度和错误。目标区域不在 EUBUCCO 国家列表里时，`logging.error("Your target area does not have data in EUBUCCO.")`。V77 之后这种情况会生成空建筑网格，但 `get_building_height_grid(..., "EUBUCCO v0.1", quiet=True)` 仍打出这行错误。

## 决策

- 去掉导入时的 `logging.basicConfig`。EUBUCCO 改用包内 `get_logger`。
- `load_gdf_from_eubucco` 及它调用的下载、转换函数增加 `quiet=False`。`quiet=True` 时不写进度日志，也不写无覆盖错误。
- 下载失败、缺少 CRS、API 不可达这类警告和错误仍记录。
- `get_building_height_grid` 和 CityGML 互补 EUBUCCO 把已有的 `quiet` 传下去。
- `quiet` 已从下载缓存键排除。

默认值不变：不传 `quiet` 时，无覆盖区域仍记录原来的错误信息，并返回 `None`。

## 后果

- 导入 VoxCity 生成器不再改根 logger。
- `quiet=True` 的 EUBUCCO 生成在区域无覆盖时不再打出错误行。
