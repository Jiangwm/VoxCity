# 0029 GPU 地面辐射：不含屋顶时屋顶与水面为 NaN，与 CPU 一致（行为变更）

- 状态：已采纳（有意的行为变更）
- 日期：2026-12-16

## 背景

ADR 0026 登记过一个差异：`include_building_roofs=False`（默认）时，CPU 的 `get_direct_solar_irradiance_map` 在建筑屋顶给 NaN，GPU 版却给出数值。GPU 模块文档写明自己是 CPU 版的直接替代（drop-in replacement），同一调用换后端后得到不同的有效单元集合，会让统计（均值、面积占比）悄悄变化。经决定（V30）：GPU 跟随 CPU。

GPU 版的光线步进核函数从“自下而上第一段连续实体的顶部”出发，建筑和水体都算实体，因此屋顶、水面都会被当成地面。CPU 的规则是：自下而上找第一个“上方为空气或树、下方不是空气或树”的位置；如果下方是水（7、8、9）或负值类别（建筑 -3 等），这一列为 NaN。

## 决策

在 GPU `ground.get_direct_solar_irradiance_map` 的非反射分支中，`include_building_roofs=False` 时，用一个向量化的 numpy 掩码 `_cpu_ground_observer_valid` 复现 CPU 的观察点规则，不合规的单元置 NaN。核函数、透射率和其余单元的数值都不变。

影响：
- 屋顶单元：数值变为 NaN（本次决定的目标）。
- 水面单元：同样变为 NaN，与 CPU 一致。这是同一条 CPU 规则的一部分，一并对齐，否则两边的 NaN 掩码仍不相同。
- 依赖它的 GPU 累计辐射与日照时数本来就用 `mask_map &= ~isnan(direct)` 汇总，所以这些单元在结果中也变成 NaN，与 CPU 一致。
- `include_building_roofs=True` 和 `with_reflections=True` 的路径不变。

## 结果

- tests/test_cpu_gpu_parity_surfaces.py：
  - 地面直射的 NaN 掩码在 CPU 与 GPU 之间逐格相等（原测试从“CPU 有值则 GPU 有值”收紧为完全相等）。
  - 新增含水体和树的场景，方位 135° 与 250°。
  - 新增 `include_building_roofs=True` 时 GPU 仍计算屋顶。
  - 新增掩码函数与 CPU 内核 NaN 掩码逐格一致。
  - 修复前其中 5 个失败。
- CHANGELOG 的 Unreleased 部分已记录此变更。

## 遵循的最佳实践

可替换实现之间保持契约一致（Liskov / drop-in parity）；有意的行为变更写进 ADR 和变更日志，并用差分测试固定。
