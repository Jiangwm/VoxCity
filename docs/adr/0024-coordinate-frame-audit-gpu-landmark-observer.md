# 0024 坐标系审计（CPU 对 GPU）与 GPU 地标观察点修复

- 状态：已采纳（修复已验证的 bug）
- 日期：2026-12-16

## 背景

V22 修复了 CPU 地表地标可见性漏掉场景坐标到 uv 域转换的 bug。随后按同一思路审计所有消费 `create_voxel_mesh` 网格的模拟器：

- 代码审计：CPU 的 `view.py`（地表视因子、天空漫射）、`solar/radiation.py`、`solar/temporal.py`（含 precomputed_geometry 路径，转换在取出之后统一做，边界也按 uv 域计算）都已转换；GPU 的 visibility/integration 两处都已转换；GPU 太阳辐射模块全程在场景坐标中工作（`_scene_grid_bounds`、`apply_computation_mask_to_faces` 用 face_y 对应 u），自洽。导出器不与体素索引混用，不涉及此问题。
- 实测对照（TAICHI_ARCH=cpu，非对称场景）：
  - 地表地标可见性：CPU 与 GPU 166 个面逐个相同。
  - 地表视因子：两侧射线采样实现不同，中位差约 0.014；故意把 CPU 改成不转换时中位差升到约 0.071、最大差 0.45，说明当前坐标系一致。
  - 地面地标可见性：84 个单元中 4 个不一致，全部位于地标建筑本身的位置上：CPU 为 NaN，GPU 为 1。

GPU 不一致的原因：地标体素（-30）对射线透明，因此不计入 is_solid；寻找观察面时 GPU 只看 is_solid + is_tree，于是把“地面之上紧挨着的地标体素”当成空气，把观察点放进地标建筑内部，自然“看得见”地标。屋顶模式自上而下扫描时也会一路穿过地标落到地面。CPU 内核把任何非 0 体素都当作占据，因此结果是 NaN。

## 决策

在 GPU 的 `_setup_masks_kernel` 中把地标体素的 is_walkable 设为 -1，表示“占据但不可站立”；寻找观察面时把它计入占据，判断可站立时只认 is_walkable == 1。射线追踪的掩码（is_solid）不变，地标仍对射线透明。不使用 voxel_data 的路径（`_init_walkable_from_domain`）不受影响。

## 结果

- tests/test_cpu_gpu_parity_surfaces.py：地表地标逐面相等、视因子“与 GPU 接近且明显优于错误坐标系”、地面地标两种模式下 CPU 与 GPU 逐格相等。修复前地面用例 2 个失败；回退 V22 修复时地表地标用例失败。
- 地面结果中位于地标自身的单元由 1 变为 NaN，其他单元不变。

## 遵循的最佳实践

用差分测试（CPU 参考实现对 GPU 实现）守住同一功能的多个实现；坐标系约定在每个边界显式转换并有测试守护。
