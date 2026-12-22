# 0087 GSI 3D Basic Map 建筑计数日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V87

## 背景与问题

`load_gdf_from_gsi3d` 读完用户提供的 GSI 3D 图幅后，会记录建筑数量和缺高度数量：

```
GSI 3D Basic Map: 3 buildings from 1 sheet(s); 1 without height (maxElv - grElv)
```

实测：写好一份合成 GML 后，`get_building_height_grid(..., "GSI 3D Basic Map", quiet=True)` 仍写出这行 INFO。加载函数没有 `quiet` 参数，生成器也没有把已有的 `quiet` 传下去。互补建筑走同一条加载路径。

## 决策

- `load_gdf_from_gsi3d` 增加 `quiet=False`。`quiet=True` 时不写上述建筑计数进度。
- `_load_gsi3d_buildings` 把调用方 kwargs 里的 `quiet` 传下去。底图和互补建筑都走这个入口。

默认值不变：不传 `quiet` 时，仍记录原来的建筑计数。

## 后果

- `quiet=True` 的 GSI 3D 建筑生成不再漏出计数日志。
- 直接调用 `load_gdf_from_gsi3d` 时，也可以用 `quiet=True` 关掉这行日志。
