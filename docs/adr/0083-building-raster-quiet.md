# 0083 建筑栅格化的缺高度统计兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V83

## 背景与问题

`get_building_height_grid(..., quiet=True)` 已经不写“Creating Building Height grid”。建筑栅格化 `create_building_height_grid_from_gdf_polygon` 仍无条件记录底图里有多少轮廓没有高度：

```
0 of the total 1 building footprint from the base data source did not have height data.
```

实测：用带高度的 GeoDataFrame 跑 `get_building_height_grid(..., building_gdf=..., quiet=True)`，这行 INFO 仍会出现。CityGML 路径调用同一个栅格化函数，也没有把 `quiet` 传进去。

## 决策

- `create_building_height_grid_from_gdf_polygon` 增加 `quiet=False`。`quiet=True` 时不写缺高度统计。
- `get_building_height_grid` 的各条栅格化调用，以及 `get_voxcity_CityGML`，把已有的 `quiet` 传下去。
- 重叠检测失败这类警告仍记录。

默认值不变：不传 `quiet` 时，仍记录原来的缺高度统计。

## 后果

- `quiet=True` 的建筑网格生成不再漏出缺高度统计。
- 直接调用栅格化函数时，也可以用 `quiet=True` 关掉这行日志。
