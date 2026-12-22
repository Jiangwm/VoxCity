# 0079 CityGML 互补建筑下载使用调用方的 output_dir

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V79

## 背景与问题

`get_voxcity_CityGML` 先读取 `output_dir`，创建该目录，然后从 kwargs 里弹出这个键。土地覆盖、树冠和 DEM 继续使用已经解析好的局部变量。

互补建筑下载仍写 `kwargs.get("output_dir", "output")`。弹出之后这个读取总是得到默认值 `output`。实测：传入 `output_dir="/tmp/voxcity-citygml-outdir"` 且互补源为 Microsoft Building Footprints 时，`get_mbfp_gdf` 收到的目录是 `output`。EUBUCCO 互补和 Open Building / DSM-DTM 互补栅格走同一条读取。

## 决策

- CityGML 互补 Microsoft 建筑轮廓、EUBUCCO、Open Building 2.5D Temporal 和 DSM-DTM 栅格都使用已经解析的 `output_dir`。
- 默认值仍是 `output`。栅格流水线的互补下载本来就接收 `cfg.output_dir`，行为不变。

## 后果

- `get_voxcity_CityGML(..., output_dir=...)` 的互补建筑文件写到调用方指定的目录。
- 未传 `output_dir` 时，文件仍写到 `output`。
