# 0040 CPU get_view_index 支持 show_plot

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V41

## 背景与问题

CPU 版 `get_view_index` 无论如何都会画图，并不读取 `show_plot`；GPU 版支持 `show_plot`（默认 True）。V36（ADR 0035）加入未知参数警告后，按 GPU 习惯给 CPU 版传 `show_plot=False` 会收到"被忽略"的警告。警告本身属实，但这个参数很常用，而且 CPU 和 GPU 本应是同一个接口。

## 决策

CPU `get_view_index` 改为读取 `kwargs.get("show_plot", True)`，为假时跳过绘图。默认 True，与原先"总是画图"的行为一致；计算结果不受影响。`show_plot` 已加入已知参数集合，传入时不再警告。ADR 0035 差异表里 VI 一行的 GPU-only 项 `show_plot` 随之消失。

## 结果

- `tests/test_cpu_view_index_show_plot.py`：默认调用画 1 张图；`show_plot=False` 不画图、不发出警告，结果与默认调用逐位相同。
- CHANGELOG 已添加条目。

## 遵循的最佳实践

CPU 和 GPU 的 drop-in 接口保持一致；新增开关的默认值保留原有行为（backward-compatible default）。
