# 0097 缺失地形返回与模型同形状的平坦 DEM

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V97

## 背景与问题

`create_dem_grid_from_gdf_polygon` 用最近邻把地形表插到网格上。CityGML 加载器在瓦片里没有地形时返回 `terrain_gdf=None`。默认 CityGML 路径会把这个 `None` 交给栅格化，随后在读 `columns` 时失败。

调用方传入空地形表时，最近邻没有可采样的点，网格被填成全 NaN。体素化用 `np.min(dem_grid)` 做高程归零，再计算最大高度，于是抛出 `ValueError: cannot convert float NaN to integer`。

实测：
- `get_voxcity_CityGML(..., terrain 缺失)` 失败：`AttributeError: 'NoneType' object has no attribute 'columns'`。
- `get_voxcity(..., terrain_gdf=空表)` 和 CityGML 空地形表都失败：`ValueError: cannot convert float NaN to integer`。
- 地形点的 `elevation` 全是 NaN 时，同样得到全 NaN 网格并在体素化阶段失败。

空植被表已经返回全 0 网格。缺失地形没有对应处理。

## 决策

- `terrain_gdf` 为 `None` 或空表时，按矩形和 `meshsize` 返回全 0 的 DEM，形状与有地形时相同。矩形小于网格尺寸时，仍按原规则返回空数组。
- 插值之后如果网格没有任何有限高程，抛出 `ValueError`，说明地形表没有可用高程。这样坏数据不会再落到体素化里变成难以理解的 NaN 转换错误。
- 有有效高程时的最近邻插值不变。

## 后果

- 没有地形的 CityGML 模型可以生成，DEM 为平坦零高程。
- 空的 `terrain_gdf` 不再让 `get_voxcity` 在体素化阶段失败。
- 高程全是 NaN 的地形表会得到明确的 `ValueError`。
