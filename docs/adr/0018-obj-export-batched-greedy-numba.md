# 0018 OBJ 导出：numba 贪心网格化加批量顶点去重

- 状态：已采纳
- 日期：2026-12-16

## 背景

V5（ADR 0006）之后，export_obj 负载（100×100×36 合成城市）仍要约 0.98 s。剖析显示，约 0.73 s 花在 mesh_faces 逐个矩形的 Python 操作上：构造顶点元组、查 vertex_dict、为每个三角形建字典。另有约 0.19 s 花在 Python 版贪心网格化上。

## 决策

1. 新增 `_greedy_rectangles_nb`：把 `_greedy_rectangles` 逐行移植到 numba，返回 (u, v, width, height, value) 数组，顺序与原生成器完全相同。
2. 新增 `_export_faces_fast`：每一层算出与原来相同的 mask，用 numpy 按 mesh_faces 的浮点表达式（float(u) * voxel_size 等）、角点布局和绕序生成全部角点。之后整体做一次 `np.unique(axis=0)`，按首次出现的位置排名得到 1 起始的顶点编号，这与共享 vertex_dict 时按首次使用编号的效果相同。三角形按材质首次出现的顺序分组，组内保持原顺序。
3. 写文件时，顶点和面片行使用与原来相同的 f-string 格式。
4. 以下情况仍走原来逐层调用 mesh_faces 的路径：
   - mesh_faces 被替换（测试或用户 monkeypatch，原有差分测试就靠这个机制继续生效）；
   - 数组不是整数类型，或者是 uint64；
   - voxel_size 不是有限正数。

   坐标全部 ≥ 0 且有限，不存在 -0.0 和 NaN，所以 np.unique 的比较与 dict 的键相等完全一致。

## 结果

- export_obj：中位数 981/992 ms → 445/439 ms（交替两轮，单线程），约快 2.2 倍。OBJ/MTL 字节指纹 458696139d2af8ec 不变。
- 测试：
  - tests/test_exporter_obj_batched_fastpath.py：对 int8/16/32/64、uint8，体素尺寸 1.0、整数 2、0.7、1e-3，以及单体素、空网格、浮点回退，逐字节比较 OBJ/MTL；并在开启 JIT 的子进程里，用 200 个随机 mask 逐个矩形比较 numba 贪心与 Python 生成器的结果。
  - 原有的 test_exporter_obj_greedy_fastpath 现在直接比较快路径与旧版 mesh_faces 的输出。

## 遵循的最佳实践

热循环用 numba，其余工作批量交给 numpy；保留旧路径作为参考实现和回退；用字节级差分测试证明输出不变。
