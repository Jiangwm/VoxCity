# 0021 建筑高度栅格化：投影坐标系的建筑轮廓先转成 EPSG:4326

- 状态：已采纳（修复已验证的 bug）
- 日期：2026-12-16

## 背景

在边界情况排查中，用同一组建筑轮廓分别以 EPSG:4326 和 EPSG:3857 调用 `create_building_height_grid_from_gdf_polygon`：4326 得到 208 个建筑单元，3857 却得到全 0 的网格，而且没有任何警告。原因是函数直接用经纬度的 rectangle_vertices 构造包围盒，再对 gdf 做 `intersects` 过滤，从不检查 gdf 的 CRS。投影坐标（米）和经纬度包围盒永远不相交。同一模块中的植被、地形、树冠函数都会先调用 `normalize_gdf_crs`，唯独建筑函数没有。

## 决策

在函数入口新增 `_to_wgs84_if_projected`：CRS 存在且不是 EPSG:4326 时，把 gdf（以及 gdf_comp）转到 EPSG:4326。没有 CRS 的输入保持原样：它们一直被当作经纬度处理，没有警告；这里不引入新的 UserWarning，以免改变现有调用的行为。EPSG:4326 的输入完全不受影响。

## 结果

- 投影坐标系的输入（3857、32654、6677）在 precise 和非 precise 两种模式下，都与 4326 输入的高度网格和 ID 网格逐元素相同。返回的 filtered_gdf 是 EPSG:4326。
- 测试：tests/test_buildings_projected_crs.py（8 个用例），改动前其中 7 个失败。

## 遵循的最佳实践

在边界处统一坐标系（normalize at the boundary）；同一模块的公开入口对输入的约定保持一致。
