# 0038 清理 "got multiple values for keyword argument" 一类崩溃，并加静态防护

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V39

## 背景与问题

V37 和 V38 修了两处同类 bug：包装函数调用内部函数时显式写了 `x=...`，同时又转发 `**kwargs`，如果调用方也传了 `x`，就会抛出 `TypeError: got multiple values for keyword argument 'x'`。为了一次查全，写了 AST 扫描脚本 `VoxCity-notes/scan_kwarg_collisions.py`：在所有带 `**kwargs` 的函数中，找出调用时显式传参、同时转发 kwargs、而该键在调用前（或调用参数里）没有被 `pop` 掉的情况。共 53 处命中，逐一审查后，以下几处是调用方确实可能传入的键：

| 位置 | 键 | 后果 |
|---|---|---|
| CPU `get_global_solar_irradiance_using_epw`（instantaneous 分支） | `show_plot` | 传 `show_plot=False` 就会崩溃 |
| GPU `get_sky_view_factor_map` | `mode` | 崩溃（CPU 版不读取 mode，直接忽略） |
| 旧接口 GPU `get_sky_view_factor_map_gpu` | `elevation_min_degrees` / `elevation_max_degrees` / `mode` | 崩溃。ADR 0036 当时写它"不受影响"，实际有同样的问题，在此更正 |

其余命中都是调用方没有理由传入的键：
- cumulative/sunlight 内部逐时次计算的太阳方位角、仰角、DNI、DHI，以及 weather_df/lon/lat/tz；
- exporter 已经用位置参数给出的基础文件名；
- pipeline 内部参数。

另有几处属于扫描误报：EPW 包装函数在调用参数里内联 `kwargs.pop(...)`，Python 会先求值这些参数，所以不会冲突。

## 决策

- 三处都改为先取出再显式传入：`show_plot=kwargs.pop("show_plot", True)`；仰角参数用 `kwargs.pop('elevation_*', 0.0/90.0)`；SVF 总是 sky 模式，`mode` 直接丢弃，与 CPU 的语义一致。默认值都不变。
- 静态防护：`tests/test_kwarg_collisions.py` 内置同样的扫描（能识别调用参数里内联的 pop）。新出现的冲突，只要不在已审查清单里、也不是逐时次键，测试就会失败。

## 结果

- 新增 6 个测试：
  - 静态防护；
  - 已修复的冲突确实消失；
  - EPW 瞬时计算时 `show_plot` 按传入值透传（默认 True，传 False 时为 False），且不会混入 kwargs；
  - GPU SVF 传 `mode` 时结果不变；旧接口的默认结果与新接口一致，仰角参数生效。
- 在修复前的代码上运行，这些测试有 5 个失败（已用 git stash 验证）。
- CHANGELOG 的 Fixed 下已添加条目。

## 遵循的最佳实践

一类 bug 一次查全，不逐个打补丁（fix the class, not the instance）；用静态分析测试防止回归，例外清单写明审查理由；默认路径不变。
