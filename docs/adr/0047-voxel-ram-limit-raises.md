# 0047 max_voxel_ram_mb 超限时真正抛出 MemoryError

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V47

## 背景与问题

`update.py` 写明：`max_voxel_ram_mb` 是体素网格分配的内存上限，超出时抛出 `MemoryError`。`Voxelizer._estimate_and_allocate` 也确实在估算值超限时 `raise MemoryError`。但整段估算、打日志和这次 raise 都被 `except Exception: pass` 包住，于是上限从未生效：传入 `max_voxel_ram_mb=0.0001` 仍会分配网格。

现有测试 `test_memory_limit` 甚至写着 “exception is caught”，把这个缺陷当成了预期行为。

## 决策

- 估算与上限检查不再放进宽泛的 except。只有日志失败可以忽略。
- 超限时按文档抛出 `MemoryError`，消息保持原样。
- 更新原先接受吞掉异常的测试，使其断言 `MemoryError`；另增直接调用 `_estimate_and_allocate` 的用例，覆盖超限与未超限。

## 后果

- 调用方设置过低的 `max_voxel_ram_mb` 时会失败，而不是悄悄分配大网格。
- 未设置上限、或估算值未超限时，行为不变。
