# 0101 互补栅格为多部件建筑补高度

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V101

## 背景与问题

`extract_building_heights_from_geotiff` 只处理 `geom_type == 'Polygon'` 的轮廓。互补源 Open Building 2.5D Temporal、England 1m DSM-DTM、Netherlands 0.5m DSM-DTM 都走这个函数，给缺高度的建筑填栅格高度。

实测：同一块区域上，高度为 0 的 `Polygon` 轮廓从互补 GeoTIFF 得到 20 m，栅格最大高度也是 20 m。同样位置的 `MultiPolygon` 轮廓高度仍是 0，栅格最大高度也是 0。

建筑栅格化本身接受 `MultiPolygon`。地标查询在 V100 也已经接受这类轮廓。

## 决策

- 互补栅格补高度时，`Polygon` 和 `MultiPolygon` 都处理。
- `Polygon` 仍按外环坐标变换后掩膜，行为和原来一致。
- `MultiPolygon` 先变换到栅格坐标系，再按整栋轮廓掩膜取平均高度。
- 已有高度的建筑仍然不改。

## 后果

- 多部件建筑在互补栅格覆盖范围内可以得到高度，不再保持 0。
- 普通 `Polygon` 轮廓的互补高度结果不变。
