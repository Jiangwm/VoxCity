# 0036 GPU get_sky_view_factor_map 支持 CPU 版的 N_rays 与仰角范围参数

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V37

## 背景与问题

V36（ADR 0035）对比 CPU 和 GPU 读取的参数时发现，GPU 版 `get_sky_view_factor_map` 虽然声称是 drop-in 替换，却有两处与 CPU 不一致：

1. `elevation_min_degrees` / `elevation_max_degrees`：CPU 读取这两个参数（默认 0/90）；GPU 在内部把 0.0/90.0 硬编码后传给 `get_view_index_gpu`，同时又把 `**kwargs` 原样转发，用户只要传了这两个参数就会抛出 `TypeError: got multiple values for keyword argument`（已复现）。
2. `N_rays`（CPU 的大写写法）：GPU 只认小写的 `n_rays`。用 fibonacci 采样时，传 `N_rays=8` 和 `N_rays=400` 结果完全相同（已复现），参数被静默忽略。

## 决策

GPU 包装函数和 CPU 版使用同一套键和默认值：`N_rays`/`n_rays`、`ray_sampling`（默认 'grid'）、`elevation_min_degrees`（默认 0）、`elevation_max_degrees`（默认 90）都先从 kwargs 里取出，再显式传给 `get_view_index_gpu`。docstring 也补上了这些参数。旧接口 `get_sky_view_factor_map_gpu` 使用显式参数，不受影响，保持不变。

## 结果

- 默认调用与修复前的调用逐位相同（测试中逐字复现了旧的内部调用并做比较）。
- `tests/test_gpu_svf_kwargs.py`，覆盖：
  - 仰角参数不再崩溃，且确实生效；
  - `N_rays` 与 `n_rays` 结果一致，与 `N_rays=400` 不同，也不再触发未知参数警告；
  - 默认调用结果不变；
  - 相同的 fibonacci 射线下，GPU 与 CPU 的 SVF 平均绝对差 < 0.05（两者的差异来源见 ADR 0026）。
- CHANGELOG 的 Fixed 下已添加条目。

## 遵循的最佳实践

drop-in 替换必须接受同一套参数（Liskov 式的接口一致性）；先复现再修，用回归测试固定行为；默认路径逐位不变，保证修复只影响原来出错的调用。
