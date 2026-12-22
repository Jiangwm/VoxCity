# 0048 CityGML 路径的 CRS 转换失败不再被吞掉

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V48

## 背景与问题

`load_buid_dem_veg_from_citygml` 把建筑、地形、植被标成 EPSG:6697。`get_voxcity_CityGML` 随后把它们转到 EPSG:4326，再写入 `extras['building_gdf']`。地标可见性和交互编辑都用经纬度点去查这份 GeoDataFrame。

这段转换被 `except Exception: pass` 包住。一旦 `to_crs` 失败，函数继续往下跑，`extras['building_gdf']` 仍停在加载器的坐标系。若轮廓坐标是投影米制，经纬度查询对不上任何建筑。互补建筑 GeoDataFrame 的同类转换也被同样吞掉。

建筑栅格化在 ADR 0021 之后会自己再转一次 CRS，所以高度网格有时仍能算对；但模型里存下来的轮廓坐标系已经错了。这与 ADR 0020 的原则相同：失败可以暴露，但不能静默。

## 决策

- 抽出 `_ensure_gdf_geometry` 与 `_reproject_gdf_to_epsg4326`，建筑 / 地形 / 植被和互补建筑共用同一套转换。
- 转换失败原样抛出，不再 `pass`。
- 缺 CRS 时仍按原行为标成 EPSG:4326；已经是 EPSG:4326 的输入不变。

## 后果

- 调用方能看到真正的 CRS 错误，而不是拿到一份坐标系错误的模型。
- 转换成功时，`extras['building_gdf']` 仍是 EPSG:4326，地标查询结果不变。
