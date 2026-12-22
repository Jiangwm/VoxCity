# 0069 互补建筑栅格的 ValueError 不再被吞掉

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V69

## 背景与问题

`get_building_height_grid` 在互补源为 `Open Building 2.5D Temporal` 或 DSM-DTM 时，用宽泛的 `except Exception` 包住下载和栅格化。Earth Engine 不可用时回退到只用基底建筑，这是既有行为。

同一段代码也会吞掉栅格化抛出的 `ValueError`。实测：Earth Engine 下载被模拟为成功之后，让 `create_building_height_grid_from_gdf_polygon(..., geotiff_path_comp=...)` 抛出 `ValueError`，函数仍返回基底建筑高度网格，最大值 10 m。调用方以为互补高度已经写进去了。

`get_voxcity_CityGML` 的同一互补源没有这层吞错。

## 决策

- 互补栅格路径把 `ValueError` 原样抛出。
- Earth Engine 或下载失败（非 `ValueError`）仍回退到只用基底建筑。
- CityGML 路径不变。

## 后果

- 互补栅格文件损坏或栅格化参数错误会立刻失败，不再生成一份看起来成功、却丢掉互补高度的模型。
- 离线或 Earth Engine 失败时，已知互补栅格源仍可只用基底建筑继续生成。
