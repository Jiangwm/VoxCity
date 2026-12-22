# 0098 CityGML 无建筑时返回空建筑网格

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V98

## 背景与问题

`load_buid_dem_veg_from_citygml` 在瓦片里没有建筑时返回 `building_gdf=None`。`get_voxcity_CityGML` 只在结果不是 `None` 时做坐标转换，然后把原值交给建筑栅格化。栅格化会读 `gdf.geometry`。

实测：把 CityGML 加载器换成返回 `(None, terrain, None)` 后，`get_voxcity_CityGML` 抛出 `AttributeError: 'NoneType' object has no attribute 'geometry'`。同一加载器返回带几何列的空建筑表时，生成成功，建筑高度全为 0。

EUBUCCO 和 GBA 的 `None` 已经在 `get_building_height_grid` 里改成空表（ADR 0077）。CityGML 路径没有走那个函数。

## 决策

- CityGML 建筑表为 `None` 时，改用带 `id`、`height`、`min_height`、`geometry` 列的空 GeoDataFrame，CRS 为 EPSG:4326。
- 互补建筑源仍按原规则加载。空的 CityGML 基础表可以再补上互补轮廓。
- 有建筑时的转换和栅格化不变。加载器本身仍可返回 `None`。

## 后果

- 没有建筑的 CityGML 瓦片可以生成空建筑模型，而不是 `AttributeError`。
- `city.extras['building_gdf']` 在这种情况下是空表，编辑器和地标查询读到的是空表。
