# 0055 mapvis 重新把生成网格画到底图上

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V55

## 背景与问题

`mapvis` 一直是 `get_voxcity` 的已知参数，默认 `False`，并写进 `PipelineConfig`。早期生成器在体素化之前，会按这个开关把地表覆盖、建筑高度、树冠高度和 DEM 画到底图上。文档写的是 “Whether to visualize grids on map”。

后来生成流程改成 pipeline 之后，开关还在，绘图调用没有了。`mapvis=True` 既不报未知参数警告，也不画任何图。`gridvis` 仍会画普通网格图，所以这个问题不容易从默认路径看出来。

CityGML 入口共用同一份已知参数表，同样接受 `mapvis` 却从不读取。

## 决策

- 抽出 `visualize_generation_grids_on_map`，按原来的四张图、透明度 0.7、12×8 画幅、不画格边来调用现有的 basemap 绘图函数。
- `get_voxcity` 的 pipeline 和 `get_voxcity_CityGML` 都在网格已经定稿、体素化之前读取该开关。
- 默认仍是 `False`，不传或传 `False` 时行为与修复前相同。
- 底图名沿用原来的 `CartoDB light`；当前底图模块会把它映射到默认的 Esri 浅色底图。

## 后果

- `mapvis=True` 会重新画出四张底图。
- 默认生成路径不增加绘图。
