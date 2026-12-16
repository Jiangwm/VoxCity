# 0027 地表网格提取与导出失败写入日志

- 状态：已采纳
- 日期：2026-12-16

## 背景

ADR 0020 之后做第二轮宽泛 `except Exception` 排查（不含下载器、交互绘图、地理编码）。地表视因子、地表地标可见性（CPU 与 GPU 各一份）在 `create_voxel_mesh` 抛异常时只 print 一行然后返回 None；OBJ 导出失败也只 print。在 notebook 之外（脚本、服务、批处理）print 往往没人看，调用方拿到 None 却不知道原因，异常栈也丢了。这和 V8 / ADR 0020 处理过的问题是同一类。

其余命中项判断为合理的尽力而为：设置 numba 线程数、可选的可视化、OBJ 导入的分组启发式（文档明确说失败时返回 None 让调用方回退）、坐标转换（已记 error 日志）、跳过无效建筑几何（已记 warning）。

## 决策

在这 9 处 print 旁边各加一条 warning 日志，带 `exc_info=True`，分别覆盖 CPU 的 view.py、landmark.py 以及 GPU 的 visibility/integration.py、solar/integration/building.py。print 保留，以免改变现有输出；返回值不变。

## 结果

- tests/test_mesh_failures_logged.py：注入网格提取失败，检查 voxcity 日志器收到带异常栈的 warning（CPU 视因子、CPU 地标、GPU 视因子），并检查成功路径没有 warning。改动前 3 个失败。

## 遵循的最佳实践

失败要大声报告（fail loudly），并保留异常栈；用日志系统而不是只用 print（与 ADR 0020 一致）。
