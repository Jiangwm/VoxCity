# 0042 Taichi 运行时重置时统一作废各模块的字段缓存

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V42（修复过程中发现）

## 背景与问题

V42 新测试在全量测试套件中触发了解释器段错误（Fatal Python error: Segmentation fault），单独运行时却能通过。最小复现（原始代码同样崩溃，与 V42 改动无关）：

1. 先调用 GPU 可见性（例如 `get_sky_view_factor_map`），缓存一个 8×8×8 的 Domain；
2. 在另一个形状的城市上调用 GPU `get_direct_solar_irradiance_map`，solar 模块缓存 GPU 光线追踪器（Taichi 字段）；
3. 调用 `get_diffuse_solar_irradiance_map`：内部走可见性 SVF，发现形状变化后执行 `ti.reset()`；
4. 调用 `get_global_solar_irradiance_map`：内部 direct 复用第 2 步缓存的字段，而这些字段属于已销毁的运行时，内核启动时段错误。

根因：`ti.reset()` 会销毁全部 Taichi 字段，但 visibility 与 solar 两个模块各自持有模块级字段缓存，谁执行重置就只清理自己的缓存。在 notebook 里交替跑可见性和辐射计算（日常用法）就会导致进程崩溃。

## 决策

- 在 `simulator_gpu/init_taichi.py` 中新增 `register_reset_callback(cb)` 注册表，`reset()` 在清除初始化标志后依次调用所有回调（重复注册视为无操作）。
- 现有所有执行 `ti.reset()` 的位置（visibility 的形状变化与 reset 函数、solar 的 `reset_solar_taichi_cache`）本来就会紧接着调用 `init_taichi.reset()`，因此调用点无需改动。
- solar caching 注册 `_drop_solar_field_caches`（清空 radiation/building/ray tracer/volumetric 四个缓存）；visibility 注册 `_drop_visibility_field_caches`（清空 Domain 与两个 workspace 缓存）。
- 被清空的缓存在下次调用时按原有逻辑重建，数值结果不变（全局辐射值与未发生重置时逐位一致）。

遵循的最佳实践：观察者/回调注册表模式。共享资源（Taichi 运行时）的生命周期事件由唯一的所有者广播，而不是让每个使用方去猜测别人是否重置过；同时修复根因而非在测试中绕开（principle-fix-root-causes）。

## 考虑过的方案

- **调整测试顺序或缩小网格，绕开崩溃**：掩盖了真实的用户可见崩溃，否决。
- **每次调用前校验字段是否仍然有效**：Taichi 不提供可靠的字段存活查询接口，否决。
- **禁止 visibility 执行 `ti.reset()`**：会导致字段在 GPU 内存中无限累积（这正是当初引入重置的原因），否决。

## 结果

- `tests/test_taichi_reset_cache_invalidation.py`（3 个测试）：
  - 注册表约定：回调只执行一次，重复注册无效；
  - 两个模块的回调已注册，且会清空全部缓存；
  - 在子进程中复现上述 4 步序列（崩溃只会表现为测试失败，不会拖垮整个测试套件）。修复前子进程返回 -11（SIGSEGV），修复后返回 0，并断言 global = direct + diffuse。
- CHANGELOG 的 Fixed 下已添加条目。
