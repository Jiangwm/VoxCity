# 0059 CLI generate 不再画网格图，`-q` 真正安静

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V59

## 背景与问题

CLI 模块说明和命令行指南都写明：画图留在 Python 里做。`voxcity generate` 却直接调用 `get_voxcity`，而后者默认 `gridvis=True`，面向 notebook。结果是命令行生成模型时会去画土地覆盖、建筑高度、树冠和 DEM 图。

`-q` / `--quiet` 的帮助是“only print warnings and errors”，指南写的是“print only warnings”。实现只把 `voxcity` 日志器调到 WARNING。`get_voxcity` 默认并行下载，pipeline 用 `print` 打进度横幅；CLI 自己也会 `print` “saved …” / “exported …”。这些都不走日志，所以 `-q` 之后仍然刷屏。

## 决策

- `voxcity generate` 固定传入 `gridvis=False`、`mapvis=False`。
- `-q` 时再传入 `quiet=True`、`print_class_info=False`，并关掉 generate / export / examples fetch 的成功提示。`save_voxcity` / `save_h5` / `save_results_h5` 增加 `quiet=False`，CLI 在 `-q` 时传入 `quiet=True`，避免 HDF5 保存那一行 `print` 漏出来。默认仍打印，Python 调用方行为不变。
- pipeline 的并行下载横幅和 OSM 树冠进度 `print` 在 `quiet=True` 时不再输出。
- `voxcity info` 和 `voxcity examples list` 的职责就是把结果写到 stdout，`-q` 不关掉它们。

## 后果

- 命令行生成不再弹出网格图。
- `-q generate` / `-q export` 不再打印进度和成功行；错误仍写到 stderr。
- 不带 `-q` 的 Python `get_voxcity` 默认行为不变。
