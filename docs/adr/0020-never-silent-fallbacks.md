# 0020 回退路径不再静默：失败一律记 warning

- 状态：已采纳
- 日期：2026-12-16

## 背景

V8（ADR 0010）发现过：一个吞掉异常的回退让 JIT 快路径失效了很久，却没有任何人察觉。这次排查计算模块中的宽泛 `except Exception`，找到四处同类问题：

1. `create_land_cover_grid_from_gdf_polygon`：整类批量栅格化失败后，改为逐个几何体重试，仍然失败的几何体直接 `continue`。这些地类多边形就从结果里消失了，用户却毫不知情。
2. 同一函数里，海洋检测失败只记了 info 级别（消息本身写着 "Warning"），默认日志级别下看不到。
3. `get_surface_view_factor`：快路径失败后，只有 debug=True 时才 print 一行，然后静默走慢路径。
4. `process_grid`：优化版失败后用 print 输出，不走日志系统。

## 决策

- 第 1 处：批量失败时记 warning，带异常栈和几何体数量；逐个重试后若仍有失败，再记一条 warning，说明丢弃了几个、共几个、属于哪一类。
- 第 2 处：日志级别从 info 改为 warning，消息不变。
- 第 3 处：保留原来的 debug print，另外加一条 warning，带异常栈，与 ADR 0010 的视域指数快路径一致。
- 第 4 处：print 改为 `_logger.warning`，带异常栈。

计算结果完全不变，只增加了可见性。下载器、交互式绘图（draw/*）和地理编码里的宽泛 except 是网络和界面层面的尽力而为，不在本次范围内。

## 测试

tests/test_never_silent_fallbacks.py：用 monkeypatch 注入失败，检查 voxcity 日志器收到 warning。还检查了：地类结果里只缺被丢弃的那个多边形；表面视域因子与 fast_path=False 的结果逐位一致；process_grid 的回退结果与优化版一致；成功路径不产生 warning。改动前，其中 2 个用例失败。

## 遵循的最佳实践

失败要大声报告（fail loudly）：回退可以有，但不能静默；用日志系统而不是 print。
