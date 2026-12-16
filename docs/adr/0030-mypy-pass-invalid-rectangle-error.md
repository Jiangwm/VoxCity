# 0030 mypy 检查本分支改动的模块：修正错误标注，矩形顶点不足时给出明确错误

- 状态：已采纳
- 日期：2026-12-16

## 背景

pyproject 的开发依赖里已经有 mypy，但虚拟环境没装。本次只在 .venv 装了 mypy（开发用，不进运行时依赖），对本分支改动过的 21 个 src 文件跑非严格检查（--ignore-missing-imports --follow-imports=silent）。

结果分三类：
1. GPU 模块里大量 taichi 标注（ti.template() 等）和隐式 Optional 默认值：都是噪声或风格问题，不改。
2. 标注本身写错了（行为没问题）：
   - `_greedy_rectangles(mask: List[List[Any]])` 实际接收 ndarray（V13 加的标注有误）；
   - `overlapping_footprint: any` 把内置函数 any 当成了类型；
   - `land_cover_classes: Dict[str, Any]` 的键其实是 RGB 元组；
   - `compute_cell_center_coords` 会返回 None，标注却写 dict；
   - 两个空字典缺类型标注。
3. 真实的健壮性问题：`compute_grid_geometry` / `compute_cell_center_coords` 在顶点少于 4 个时返回 None，而 `create_building_height_grid_from_gdf_polygon`、`create_land_cover_grid_from_gdf_polygon`、`create_canopy_grids_from_tree_gdf`、`create_land_cover_grid_from_geotiff_polygon` 直接对结果取下标。实测前三个都抛 `TypeError: 'NoneType' object is not subscriptable`，看不出问题出在哪。

## 决策

- 第 2 类：只改标注，不改代码行为。
- 第 3 类：在 raster/core.py 新增 `require_grid_geometry` 和 `require_cell_center_coords`。它们在顶点不足时抛 `InvalidRectangleError`，消息写明需要至少 4 个顶点以及实际收到几个。上述四个入口改用这两个函数。这个异常同时继承 ValueError 和 TypeError，原来捕获 TypeError 的调用方不受影响。合法输入的结果完全不变。
- 剩余未处理的：voxelizer 中可选依赖的 jit 回退写法、trimesh visual 的联合类型、一处 mypy 无法通过布尔变量收窄的类型。这些是写法或误报，不改。

## 结果

- 上述 21 个文件中，非 GPU 文件的 mypy 错误从 25 条降到 5 条（剩余都属于第 3 点列出的写法或误报）。
- tests/test_invalid_rectangle_vertices.py：8 个用例，覆盖辅助函数、异常的继承关系、合法输入原样通过，以及三个公开入口。

## 遵循的最佳实践

用类型检查发现隐藏的 None 路径；在边界处尽早给出可读的错误（fail fast with a clear message）；新异常保持向后兼容（同时继承旧的异常类型）。
