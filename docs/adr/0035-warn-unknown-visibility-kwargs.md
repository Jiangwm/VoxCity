# 0035 可视性模拟入口（CPU/GPU）对未知关键字参数发出警告

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V36

## 背景与问题

ADR 0034 解决了 `get_voxcity` 静默吞掉拼错参数的问题。可视性模拟入口也有同样的问题：`get_view_index`、`get_sky_view_factor_map`、`get_surface_view_factor`、`get_landmark_visibility_map`、`get_surface_landmark_visibility`，CPU 和 GPU 各一套，都用 `kwargs.get(...)` 读取二十来个选项。另一个难点是**内部转发**：例如漫射辐射会把调用方的整个选项字典转给 SVF，如果在 SVF 入口直接警告，用户没写错也会收到警告。

## 决策

- 新增 `voxcity.utils.kwargs_check.warn_unknown_kwargs(func_name, kwargs, known, *, skip_internal_callers=True)`，并让 `get_voxcity` 改用它，避免两份实现（代码见 ADR 0034）。
- **只在用户直接调用时警告**：如果直接调用方的模块名是 `voxcity` 或以 `voxcity.` 开头，就不警告，因为那是有意的内部转发。函数仍会返回未知键列表，便于测试。
- 每个入口的已知集合（`_GET_..._KWARGS`）由 AST 收集得到：该函数读取的键，加上它通过 `**kwargs` 转发给同模块函数时，那些函数的命名参数和读取的键，再加上 docstring 里写明的键（例如 GPU 版文档中列出、仅为兼容而接受的 `colormap/vmin/vmax`）。
- 防漂移：测试用同样的 AST 规则重新收集，断言"实际读取的键 ⊆ 已知集合"。
- 只警告、不抛错，理由与 ADR 0034 相同。

## 收集过程中发现的 CPU/GPU 差异（目前只记录）

| 函数 | CPU 读取而 GPU 不读取 |
|---|---|
| `get_view_index` | alpha, dem_grid, num_colors, num_threads, output_directory, output_file_name。GPU docstring 写了 `obj_export`，实际没有导出 |
| `get_sky_view_factor_map` | **N_rays**（GPU 只认小写 n_rays）、obj_export、dem_grid、alpha、num_colors、output_* |
| `get_surface_view_factor` | **sky_diffuse**（余弦加权）、fast_path、debug |
| `get_landmark_visibility_map` | alpha, dem_grid, output_*, vmin, vmax。GPU docstring 写了 `obj_export`，实际没有导出；CPU 版反过来不读 tree_k/tree_lad（见 ADR 0026） |

把上表中的键传给 GPU 版时，用户现在会收到"被忽略"的警告，不再静默丢弃。其中大写 `N_rays` 和 docstring 承诺却没做的 `obj_export` 属于 drop-in 承诺被破坏，列为后续修复；`sky_diffuse` 需要另写 GPU 内核，暂记在差异登记中。

## 结果

- `tests/test_unknown_kwargs_visibility.py`（25 个测试），覆盖：
  - CPU 和 GPU 各 5 个入口的防漂移检查；
  - 拼写错误在做任何计算之前就发出警告，并给出建议；
  - 已知参数能正常计算，且不产生警告；
  - 内部转发（漫射辐射 → SVF）不报警；
  - 用户直接调用时，警告指向用户代码所在的行；
  - 可以关闭内部跳过。
- CHANGELOG 的 Changed 下已添加条目。

## 遵循的最佳实践

警告要对准真正的责任方（`stacklevel` 加按调用方过滤，避免误报疲劳）；用代码从源码生成登记表、用测试防漂移（single source of truth）；在既有实现上抽出共用工具，避免重复（DRY）。
