# 0004 精确建筑栅格化：网格单元多边形批量构造

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V3

## 背景

`_process_with_geometry_intersection`（建筑轮廓 → 高度网格的精确模式，基准注释里称为生成阶段最热的 CPU 步骤）对每个候选单元调用一次 `create_cell_polygon`，并在每个“单元 × 建筑”组合里重复读取 `cell.bounds`。剖析显示单元多边形构造约占该函数一半时间。

## 决策

新增 `_build_cell_polygons`：

- 用 numpy 一次算出所有候选单元的四个角点，运算顺序与 `create_cell_polygon` 完全一致（`origin + (i*du)*u_vec + (j*dv)*v_vec`），保证坐标逐位相同；
- `shapely.polygons` 批量建多边形，`shapely.is_valid` 批量检查，无效的仍用 `buffer(0)` 修复；
- 面积和包围盒一次算好，内层循环直接取用。

单元 × 建筑的相交计算、排序与赋值逻辑一字未改。

## 结果

`bench/run_hotpaths.py --only building_grid`（1000 栋建筑、5 m 网格，7 次中位数）：1566 ms → 670 ms（约 2.3 倍），输出指纹 `2f5554bbb3a737b1` 不变。

## 遵循的最佳实践

- 向量化对象构造（shapely 2 数组 API），把与数据量成正比的 Python 开销移出循环。
- 循环不变量外提（单元包围盒只算一次）。
- 差分测试：新旧构造逐位比较，并对整条精确栅格化路径用旧构造做对照（含旋转网格、NaN/0 高度、内部轮廓、补高）。

## 后果

- 剩余热点：`process_building_footprints_by_overlap`（约 0.48 s，循环内 `iloc`）和逐对相交。留给后续里程碑。
