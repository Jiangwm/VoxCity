# 0112 树木编辑器便捷入口按关键字打开编辑器

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V112

## 背景与问题

`create_building_editor` 用关键字把建筑表、中心点和矩形传给 `edit_building`。`create_tree_editor` 的签名同样接收 `tree_gdf`、`initial_center`、`zoom` 和 `rectangle_vertices`，实现却写成 `edit_tree(tree_gdf, initial_center, zoom, rectangle_vertices)`。

`edit_tree` 只接受 `voxcity`、`initial_center` 和 `zoom`。因此 `create_tree_editor()` 以及带树木表的调用都会得到 `TypeError: edit_tree() takes from 0 to 3 positional arguments but 4 were given`。即使去掉第四个参数，树木表也会被当成 VoxCity 对象。

实测：`create_building_editor()` 返回空建筑表。`create_tree_editor()` 在打开地图前失败。`edit_tree()` 本身可以打开空编辑器。`edit_tree(city)` 仍从 `city.extras['tree_gdf']` 读取现有树木。

## 决策

- `edit_tree` 增加可选参数 `tree_gdf` 和 `rectangle_vertices`。未传入时，仍从 `voxcity.extras` 读取。
- `create_tree_editor` 改为按关键字调用 `edit_tree`，与 `create_building_editor` 一致。
- 已有的 `edit_tree(city)` 调用结果不变。

## 后果

- 调用方可以不经过 VoxCity 对象，直接打开树木编辑器。
- 通过 VoxCity 打开树木编辑器的行为不变。
