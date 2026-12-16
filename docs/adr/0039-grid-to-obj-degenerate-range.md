# 0039 模拟器 obj_export 在 vmin == vmax 时不再崩溃

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V40

## 背景与问题

边界探测时发现，`grid_to_obj` 在 `vmin == vmax` 时会 `raise ValueError("vmin and vmax cannot be the same value.")`。CPU 和 GPU 模拟器中共 9 处 `obj_export=True` 路径都把由数据推导出的范围传给它，以下常见场景都会因此崩溃：

- **夜间 / 太阳在地平线以下**：V29（ADR 0028）之后直射图全为 0。GPU 导出用 `vmin=0`、`vmax=nanmax(map)=0`；CPU 直射图在 DNI 为 0 时（EPW 夜间记录），默认 `vmax=DNI=0`。两者都会崩溃（已复现）。
- **均匀地图**：例如没有遮挡的平地，CPU 累计辐射默认 `vmin=nanmin`、`vmax=nanmax`，两者相等就会崩溃。

## 决策

- `grid_to_obj` 新增参数 `allow_degenerate_range=False`。为 True 时参照 matplotlib `Normalize` 的约定：所有有效格子映射到最低色，NaN 仍然跳过，并记录一条 `WARNING` 日志。
- **默认行为不变**：直接调用 `grid_to_obj` 且范围退化时仍然抛错，现有测试 `test_vmin_equals_vmax_raises` 继续生效。最初的方案是直接取消这个 raise，但跑全量测试时发现这条已有测试锁定了该契约。按"不删除、不弱化已有测试"的规则，改为显式开关。
- 模拟器中 9 处 `grid_to_obj` 调用都传入 `allow_degenerate_range=True`：模拟结果出现均匀值是合法情况，不应该让导出失败。
- 非退化范围的计算路径完全不变。

## 结果

- 新增 `tests/test_grid_to_obj_degenerate_range.py`，覆盖：
  - 打开开关后，三种常数地图都能导出，只有一种材质，颜色为最低色，并记录警告；
  - 默认情况下仍然抛错；
  - 正常范围在开关开或关时都输出 10 种材质；
  - CPU 直射在 DNI=0 时导出成功；
  - GPU 直射在夜间导出成功。
- CHANGELOG 的 Fixed 下已添加条目。

## 遵循的最佳实践

向后兼容地扩展公开 API（opt-in 参数，默认不变）；尊重已有测试锁定的契约；退化输入遵循成熟库的约定，降级处理并给出警告（graceful degradation）。
