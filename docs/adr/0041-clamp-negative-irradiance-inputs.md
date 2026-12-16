# 0041 太阳辐射 API 的负 DNI/DHI 输入截断为 0 并警告

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V42

## 背景与问题

V32（ADR 0031）把 EPW 文件中的缺测值和负辐射值清理为 0。但直接调用 API 时传入的标量 DNI/DHI 仍然不做校验：例如 `get_direct_solar_irradiance_map(..., direct_normal_irradiance=-5)` 会返回负的辐照度（V40 边界探测时复现）。负辐照度在物理上不可能出现，通常来自上游数据或单位处理出错，而且负值会沿着累计、导出一路传下去。

## 决策

- 在 `voxcity.utils.weather.epw` 中新增 `clamp_negative_irradiance(value, name)`，策略与 EPW 清理一致：负值改为 0，并记录一条 `WARNING` 日志。非负值、None 和 NaN 原样返回（返回同一个对象），因此白天的结果逐位不变。数组输入只把负元素改为 0。
- 在所有直接接收 DNI/DHI 的公开入口的第一行调用：
  - CPU `get_direct/diffuse/global_solar_irradiance_map`、`get_building_solar_irradiance`；
  - GPU 同名的三个地面函数、`get_building_solar_irradiance`、`get_volumetric_solar_irradiance_map`。
- global 函数内部会再调用 direct/diffuse，由于值已经被截断为 0，不会重复警告；这个截断操作重复执行也没有副作用。
- 不处理：numba 内核 `compute_solar_irradiance_for_all_faces*`，属于底层接口，由上层负责校验；用户自己传入的 weather_df 也不处理，EPW 读取路径已在 ADR 0031 中清理过。NaN 输入保持原样（会产生 NaN），不擅自替换。

## 结果

- `tests/test_negative_irradiance_inputs.py`（7 个测试），覆盖：
  - 工具函数的约定；
  - CPU 地面三种图在负输入下等于输入为 0 时的结果，并记录警告；
  - 白天结果不变，且不产生警告；
  - CPU 建筑面三种分量等于输入为 0 时的结果；
  - GPU 地面三种图；
  - GPU 建筑和体积函数在开始计算之前就完成截断。
- CHANGELOG 的 Fixed 下已添加条目。

## 遵循的最佳实践

在系统边界校验输入（validate at the boundary）；同一类数据在各条入口采用一致的清理策略（参照 ADR 0031）；降级处理并给出警告，而不是静默接受不可能出现的值。
