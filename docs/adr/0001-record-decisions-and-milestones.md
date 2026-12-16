# 0001 用 ADR 记录决策、按里程碑推进优化

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V1

## 背景

`optimize` 分支要在不改变既有行为的前提下持续做性能优化和缺陷修复。改动会被频繁打断后续接，需要一种让后来者（人或代理）能快速看懂“为什么这样做”的记录方式。

## 决策

1. 每个重要决策写一份简短的中文 MADR，放在 `docs/adr/`，在 `README.md` 索引中登记。
2. 工作按里程碑 V1、V2…… 推进。每个里程碑：使用 Conventional Commits；新增守护行为的测试；不删除、不放宽已有测试；除修复已验证的缺陷外保持行为不变；推送前本地通过既有测试与 `ruff check src`（与 CI 的 lint 任务一致，ruff 0.15.22）。
3. 性能改动必须在固定负载上测量前后中位数，并核对输出指纹；落在噪声范围内的改动不保留。
4. 不修改 `.github/workflows`。

## 离线测试基线（V1 时）

在 Python 3.12、安装 taichi（CPU）后运行：

```bash
TAICHI_ARCH=cpu pytest -m "not integration and not gee" -o addopts=""
```

结果：3224 通过、14 跳过、11 个 `integration` 用例被取消选择，耗时约 5 分钟。

- 11 个 `integration` 用例访问公网（Overpass、GSI、AWS 等），离线时排除。
- 跳过的 14 个：3 个需要 Google Earth Engine 凭据（`tests/test_downloader_gee.py`）；8 个需要缓存的演示 h5 或 GPU（`tests/test_readme_demo_gif.py`）；1 个需要可选依赖 `meshlib`（`tests/importer/test_voxelize_meshlib.py`）；其余为条件跳过。

## 遵循的最佳实践

- MADR（Markdown Architectural Decision Records）：决策、背景、后果分开写，便于审阅。
- 小步提交、每步可验证（Conventional Commits + 每个里程碑全绿再推送）。

## 后果

- 每个里程碑多花几分钟写 ADR 与报告，换来可追溯性和可恢复性。
