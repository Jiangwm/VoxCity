# 0053 target_voxel_shape 规范化失败时不再吞掉异常

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V53

## 背景与问题

`get_voxcity` 和 `get_voxcity_CityGML` 都接受 `target_voxel_shape`，用来把生成结果 pad/crop 到指定体素尺寸。规范化失败时，代码只记一条 warning，然后返回未调整的模型。

实测传入 `target_voxel_shape="bad"`：日志写着 `Shape normalization skipped`，函数仍返回原来的 `(4, 5, 6)`。调用方以为已经得到目标尺寸，后续模拟或导出会按错误尺寸继续。

这与 ADR 0020 不同：那次回退仍给出可用结果并留下 warning。这里用户明确要求了目标尺寸，失败后继续等于没执行该选项。

## 决策

- 抽出 `_apply_target_voxel_shape`，两个入口共用。
- 规范化失败原样抛出，不再 warning 后继续。
- 成功路径、默认不传该参数、以及 `allow_crop_*` / `pad_align_xy` / `pad_values` 的语义不变。日志失败仍可忽略。

## 后果

- 非法或无法应用的目标尺寸会立刻失败。
- 合法的 `target_voxel_shape` 仍按原规则 pad/crop。
