# 0002 带输出指纹的热点基准脚本

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V1

## 背景

仓库已有 `bench/test_bench_*.py`（pytest-benchmark，CI 中以 `continue-on-error` 运行），但只计时，不核对输出，无法证明“更快且结果不变”。另外 `gather_interpolation_points`（路网插值）等热点没有基准。

## 决策

新增 `bench/run_hotpaths.py`：

- 固定种子的合成数据、无网络；复用现有基准的数据构造函数。
- 每个负载先预热一次（触发 numba JIT），再跑 `--repeat` 次，报告中位数与最小值。
- 对输出计算 SHA-256 指纹（数组按 dtype、shape、原始字节；object 数组按 `repr`），优化前后指纹一致即为逐位相同。
- `--json` 输出结果，便于存档对比。

V1 基线（本机 8 核，中位数，5 次）：

| 负载 | 中位数 |
|---|---|
| building_grid（1000 栋建筑、5 m 网格） | 1566 ms |
| network_interp（400 条边、5 m 间隔） | 705 ms |
| voxelizer（200×200） | 30.2 ms |
| vi_map（48×48、96 条射线） | 2.5 ms |
| osm_parse（1000 栋） | 85.5 ms |
| h5_roundtrip（32×32×24） | 5.7 ms |

## 遵循的最佳实践

- 基准测量取多次运行的中位数，避免单次噪声；预热与计时分离。
- “先测量再优化”，并用输出指纹做差分校验（characterization testing）。

## 后果

- 不进入 pytest 收集（文件名不以 `test_` 开头），不影响 CI。
- 性能数字依赖机器，只在同一台机器上做前后对比。
