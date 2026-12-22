# 0100 多部件建筑轮廓可以选为地标

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V100

## 背景与问题

建筑栅格化用 rasterio 处理 `Polygon` 和 `MultiPolygon`。地标查询 `find_building_containing_point` 和 `get_buildings_in_drawn_polygon` 却只接受 `isinstance(..., Polygon)`。Shapely 里 `MultiPolygon` 不是 `Polygon` 的子类，所以多部件轮廓会被跳过。

实测：一份 `id=42` 的 `MultiPolygon` 建筑交给 `get_voxcity` 后，高度网格最大为 15 m，编号网格含 42。同一份表做点选和框选时，两个查询都返回空列表。把轮廓改成其中一块 `Polygon` 后，查询返回 `[42]`。

OpenStreetMap 加载器的文档写明几何可以是 Polygon 或 MultiPolygon。调用方传入的 GeoDataFrame 也可以是多部件轮廓。

## 决策

- 地标点选和框选把 `Polygon` 与 `MultiPolygon` 都当作建筑轮廓。
- 点、线和其他几何类型仍然跳过。
- 普通 `Polygon` 的查询结果不变。

## 后果

- 多部件建筑可以按编号选为地标。
- 编号网格里已经有的多部件建筑，不再因为几何类型被查询漏掉。
