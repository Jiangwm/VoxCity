# 0037 GPU 可视性包装函数：兑现 obj_export，landmark 接受 show_plot

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V38

## 背景与问题

ADR 0035 的参数对比还发现两处 GPU 版"文档承诺了却没做到"的问题：

1. GPU `get_view_index` 和 `get_landmark_visibility_map` 的 docstring 写着 `obj_export (bool): Export ... to OBJ`，但代码从不读取这个参数，传 `obj_export=True` 不会生成任何文件。CPU 版会用 `grid_to_obj` 写出结果网格（landmark 还会用 `export_obj` 额外写出标记后的体素）。GPU SVF 内部复用同一个函数，同样没有导出。
2. GPU `get_landmark_visibility_map` 调用内部函数时写死了 `show_plot=True`，同时又转发 `**kwargs`，用户传 `show_plot=False` 就会抛出 `TypeError: got multiple values for keyword argument 'show_plot'`（已复现）。这与 V37 中 SVF 仰角参数的问题同类。

## 决策

- 新增私有函数 `_export_map_to_obj`，参数、默认值和调用方式都与 CPU 版一致：`dem_grid`（默认取 DEM 或全零）、`output_directory`（默认 "output"）、`output_file_name`、`alpha`、`vmin/vmax`、`colormap`、`num_colors`（landmark 固定为 2，与 CPU 相同）。
- `get_view_index_gpu` 在 `obj_export` 为真时导出，默认文件名 `view_index`。新增仅限关键字的参数 `obj_default_name`，SVF 包装函数传入 `sky_view_factor`，与 CPU 的默认名一致。
- `get_landmark_visibility_map_gpu` 导出 `landmark_visibility.obj` 和 `voxcity_landmark_visibility.obj`，与 CPU 相同。
- landmark 包装函数改为 `show_plot=kwargs.pop('show_plot', True)`：默认值不变，传参也不再冲突。
- 未传 `obj_export` 时，行为与修复前逐位相同，不写任何文件。

## 结果

- 新增 `tests/test_gpu_visibility_obj_export.py`（5 个测试），覆盖：
  - GPU 和 CPU 生成的 OBJ 文件名完全一致（view index、landmark）；
  - SVF 的默认文件名和自定义文件名都正确；
  - 默认不写文件；
  - landmark 传 `show_plot=False` 能正常运行；
  - landmark 默认调用不变。
- GPU 的已知参数集合已同步（导出相关的键由 `_export_map_to_obj` 读取，手动登记）。
- CHANGELOG 的 Fixed 下已添加条目。

## 遵循的最佳实践

文档即契约：docstring 承诺的参数要么实现，要么删掉，这里选择实现以兑现 drop-in 承诺；复用 CPU 的导出路径，不另写一套实现；默认路径不变。
