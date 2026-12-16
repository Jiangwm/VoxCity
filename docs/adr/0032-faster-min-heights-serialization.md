# 0032 加速 min_heights 的 HDF5 序列化/反序列化

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V33

## 背景与问题

V33 重新剖析离线端到端 `get_voxcity`（600 栋合成建筑、250×249×31 网格）。除已在 V9/ADR 0011 判定为 GEOS 受限的精确建筑栅格化外，`save_results_h5` 里的 `_serialize_min_heights` 占 0.28 s（cProfile 下）。它和 `_deserialize_min_heights` 用 `np.ndindex` 逐格循环，并对每个格子做多次 `hasattr`，网格越大开销越大（save/load_voxcity 都会走这条路径）。

## 决策

- 序列化：遍历 `ravel()`（与 `np.ndindex` 同为 C 顺序），对最常见的 "list of list/tuple" 格子走快速分支；其余（None、标量、元组、数组）保留原逻辑。
- 反序列化：先把 `values` 转成 numpy float64 标量列表（与 `values[k]` 类型一致），只对非空格子构造元组；空格子仍各自拿到独立的新列表。
- **刻意保留遗留怪癖**：多列模式下最后一个不满 `n_cols` 的元组切片不在格子末尾截断，会读入下一格的值（只在混合标量/不同长度元组的非常规输入中出现）。等价性测试发现了这一点；本 ADR 只做纯性能改动，不改语义，记录在此供以后单独决定。
- 未采用：用 `np.frompyfunc` 批量生成空列表——A/B 无收益，已撤回。

## 结果

固定负载 400×400（70% 空格、25% 单段、5% 两段），交替 A/B 各 7 次取中位数：

| 函数 | 旧 | 新 | 加速 |
|---|---|---|---|
| `_serialize_min_heights` | 66.8 ms | 27.0 ms | 2.5× |
| `_deserialize_min_heights` | 146.8 ms | 85.0 ms | 1.7× |

端到端 `get_voxcity`（每轮 5 次中位数，交替 2 轮）：新 1751/1625 ms，旧 1716/1789 ms，处于噪声内；指纹 8e933514217dd136 不变。h5_roundtrip 基准指纹 385136c82bc62d30 不变。收益体现在大网格的 save/load，而非整条流水线。

测试：`tests/test_min_heights_serialization_equivalence.py` 内嵌 c498fe6 版本的遗留实现，在随机和边界输入（空网格、三维、None、标量、NaN/inf、ragged 尾部）上逐元素比较值和类型。

## 遵循的最佳实践

先测量再优化（profile-guided optimization）；对遗留实现做差分测试（differential / characterization testing），性能改动与语义修复分离。
