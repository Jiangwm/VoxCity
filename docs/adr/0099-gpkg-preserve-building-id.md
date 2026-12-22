# 0099 GeoPackage 已有建筑 id 时予以保留

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V99

## 背景与问题

`get_gdf_from_gpkg` 读入文件后一律执行 `gdf['id'] = gdf.index`。Local file 建筑路径和树木 GeoPackage 路径都走这个函数。建筑栅格化在缺少 `id` 列时才会补行号；表里已有的 `id` 会写进建筑编号网格。地标查询也从 `extras['building_gdf']` 读取 `id`。

实测：同一栋 `id=42` 的轮廓，作为 `building_gdf` 传入时，extras 和编号网格都是 42。写成 GeoPackage 再用 `building_source="Local file"` 生成后，extras 的 `id` 变成 0，地标查询返回 `[0]`。

## 决策

- GeoPackage 已有 `id` 列时保持原值。
- 没有 `id` 列时，仍用行号补上，行为与原来一致。
- CRS 转换不变。

## 后果

- Local file 建筑模型保留文件里的建筑编号，地标查询可以按这些编号选取。
- 没有 `id` 列的 GeoPackage 仍得到从 0 开始的行号。
