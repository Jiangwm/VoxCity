# 0006 OBJ 导出：贪心合并改用 Python 列表并外提循环不变量

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V5

## 背景

`export_obj` 对每个切片调用 `mesh_faces` 做贪心合并。原实现逐元素读取 numpy 数组（每次都要装箱成 numpy 标量），每个矩形还要构造中间坐标列表、调用 `create_face_vertices`、用 numpy 标量做字典键查材质。100×100×36 的合成城市导出约 1.4 s，几乎全部花在 `mesh_faces`。

## 决策

- 新增 `_greedy_rectangles(mask)`：在 `mask.tolist()` 上做同样的贪心扫描，按与原循环完全相同的顺序产出 `(u, v, width, height, value)`；全零切片直接跳过。
- `mesh_faces` 把每层不变的 `float(layer_index) * voxel_size` 外提，把“坐标轴交换 + 绕序”展开成显式元组，材质名按值缓存；面字典结构、顶点去重与编号、材质插入顺序都不变。
- 顺带修复：原实现遇到未知 `axis` 时 `continue` 前没有推进 `v`，会死循环；现在直接返回。

## 结果

`bench/run_hotpaths.py --only export_obj`（5 次中位数）：1384 ms → 866 ms（约 1.6 倍）；OBJ 与 MTL 文件逐字节相同（指纹 `458696139d2af8ec` 不变）。

## 遵循的最佳实践

- 热循环里避免 numpy 逐元素访问（标量装箱开销），先转成原生列表。
- 循环不变量外提、减少临时对象。
- 差分测试：把旧的 `mesh_faces` / `create_face_vertices` 原样放进测试，比较导出文件字节和共享状态。

## 后果

- 剩余开销主要是每个矩形的顶点去重和面字典构造；进一步加速需要改动面的数据结构（会影响 `mesh_faces` 的调用约定），暂不做。
