# 0003 路网插值改为向量化并缓存坐标转换器

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V2

## 背景

`interpolate_points_along_line`（坡度分析 `analyze_network_slopes` 的前置步骤）每条边都新建两个 pyproj `Transformer`，再对每个插值点单独调用一次 `line.interpolate` 和 `shapely.ops.transform`。后者在 shapely 2.1 已弃用，每次调用都发一条警告：`tests/test_network_graph_coverage.py` 的 5 个用例各要 9–16 秒，并产生约 252 万条警告。

## 决策

- 二维线：用 `shapely.get_coordinates` 取坐标，一次数组调用投影到 EPSG:3857；距离用 `np.arange(n+1) * interval`（与原来逐个 `i * interval` 的浮点结果相同）；用 `shapely.line_interpolate_point` 一次插值全部距离；再一次数组调用投影回 EPSG:4326。返回类型仍为 `list[Point]`。
- 坐标转换器按线程缓存（`threading.local`），因为 `gather_interpolation_points` 可能走 joblib 的 threading 后端。
- 三维线（`has_z`）保留原逐点实现 `_interpolate_points_along_line_legacy`，保证 z 值行为不变；新测试也用它做逐位对照。

## 结果

`bench/run_hotpaths.py --only network_interp`（400 条边，5 m 间隔，7 次中位数）：705 ms → 111 ms（约 6.3 倍），输出指纹 `408b2ed17d4ded49` 不变。上述 5 个测试从合计约 55 s 降到约 2 s；离线全量测试从约 287 s 降到约 83 s（同时关闭了警告收集）。

## 遵循的最佳实践

- 向量化：把逐元素的 Python 循环换成 shapely 2 / pyproj 的数组接口。
- 昂贵对象复用（缓存 Transformer），并按线程隔离以避免共享可变状态。
- 差分测试：新旧实现在随机线上逐位比较。

## 后果

- 不再调用已弃用的 `shapely.ops.transform`（二维路径）。
- 三维线仍走慢路径；实际 OSMnx 路网为二维，影响可忽略。
