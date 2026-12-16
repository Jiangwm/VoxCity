# 0022 地表地标可见性：网格坐标先转回 uv 域再追踪射线

- 状态：已采纳（修复已验证的 bug）
- 日期：2026-12-16

## 背景

扫描公开函数是否在 tests/ 中被引用，发现 21 个没有任何测试的入口，其中 `get_surface_landmark_visibility` 是计算核心。给它写特征测试时发现：一面墙正对地标塔的那一面，可见性也全是 0。

原因：`create_voxel_mesh` 输出的是场景坐标（x=v，y=u，z），而射线追踪核函数 `_trace_ray_xyz` 和地标体素位置用的是 uv 域索引（u，v，z）。`view.py` 的地表视因子早已用 `scene_points_to_uv_domain` / `scene_vectors_to_uv_domain` 做转换，GPU 版的地标可见性也有转换，唯独 CPU 版 `landmark.py` 漏掉了。结果是 u、v 互换后的面心和法线朝错误的位置发射射线，除非场景恰好关于对角线对称，结果都是错的。

## 决策

在 `get_surface_landmark_visibility` 中，把面心和法线用与 `view.py` 相同的两个函数转换到 uv 域后，再交给核函数。网格本身、面的顺序和 metadata 键都不变。

## 结果

- 新测试 tests/test_untested_entry_points.py 中的 `test_get_surface_landmark_visibility_faces`：修复前失败（朝向地标的面全为 0），修复后通过；背向地标的面仍为 0。
- 同一文件还给另外 6 个原本无测试的入口加了特征测试（地面地标可见性、tree_height_grid_from_land_cover、classify_surface_kind、compute_face_areas、find_min_n、generate_lad_profile）。

## 遵循的最佳实践

坐标系转换集中在一处并在每个调用点复用（single source of truth for coordinate frames）；为未覆盖的公开入口补特征测试（characterization tests），用测试暴露隐藏缺陷。
