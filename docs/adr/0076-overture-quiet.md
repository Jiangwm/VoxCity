# 0076 Overture 建筑合并诊断兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V76

## 背景与问题

`load_gdf_from_overture` 会把 building 和 building_part 两张表交给 `join_gdfs_vertically`。合并函数无条件打印两边的列名、列差和合并后的行数。

实测：把 `overturemaps.core.geodataframe` 换成两张各含一栋建筑的表后，`get_building_height_grid(..., "Overture", quiet=True)` 仍打印 `GDF1 columns` 和 `Combined GeoDataFrame info`。建筑高度网格本身是对的，最大值 12 m。

## 决策

- `join_gdfs_vertically` 和 `load_gdf_from_overture` 增加 `quiet=False`。`quiet=True` 时不打印这些诊断行。
- `get_building_height_grid`、互补 Overture 下载和 CityGML 互补 Overture 把已有的 `quiet` 传下去。
- `quiet` 已从下载缓存键排除。

默认值不变：不传 `quiet` 时，打印与改前相同。合并结果不变。

## 后果

- `quiet=True` 的 Overture 建筑生成不再被合并诊断打断。
- 直接调用加载器的代码默认仍看到原来的诊断行。
