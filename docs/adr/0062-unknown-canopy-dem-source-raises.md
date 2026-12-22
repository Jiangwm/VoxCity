# 0062 未知树冠与 DEM 来源改为抛出 ValueError

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V62

## 背景与问题

`get_canopy_height_grid` 只在 Earth Engine 初始化成功之后，才对未识别的树冠来源抛出 `ValueError`。离线时 `initialize_earth_engine()` 先失败，函数退回 Static 零网格。实测 `canopy_height_source="NotARealCanopy"` 得到形状 `(9, 9)`、最大值为 0 的网格。

`get_dem_grid` 把未识别的 DEM 名字送进 Earth Engine 分支。Earth Engine 不可用时，同一矩形得到平坦的零高程网格。`SourceDemStrategy` 还会把 `get_dem_grid` 的任何异常都吞成平坦 DEM，所以即便 `get_dem_grid` 开始抛错，`get_voxcity` 仍可能继续生成。

`dem_source="Local file"` 且未给 `dem_path` 时，原先抛出 `KeyError: 'dem_path'`。

已知来源在 Earth Engine 不可用时的既有回退必须保留：例如 `USGS 3DEP 1m` 仍返回平坦 DEM，ETH 树冠仍退回 Static。

## 决策

- 未知 `canopy_height_source`、未知 `dem_source` 在初始化 Earth Engine 之前抛出 `ValueError`，并列出支持的来源名。
- `OpenStreetMap` 仍视为已知树冠来源名。流水线用独立策略处理它；CityGML 仍把该名字交给 `get_canopy_height_grid`。
- `dem_source="Flat"` 直接返回对应形状的零网格。
- `Local file` 缺少 `dem_path` 时抛出 `ValueError`。
- `SourceDemStrategy` 继续在下载失败（例如 `RuntimeError`）时回退平坦 DEM，但把 `ValueError` 原样抛出。
- 已知来源的下载、栅格化，以及 Earth Engine 不可用时的回退不变。

## 后果

- 拼错树冠或 DEM 来源会立刻失败，不再得到一份看起来成功的空树冠或平坦地形。
- 依赖未知 DEM 名字自动变成平坦地形的调用需要改成显式 `dem_source="Flat"`。
