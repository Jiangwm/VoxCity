# 0068 未知地表覆盖来源在回退 OSM 之前抛出 ValueError

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V68

## 背景与问题

`get_land_cover_grid` 的未知来源 `ValueError` 写在函数末尾。只要来源不是 OpenStreetMap、OpenEarthMapJapan 或 ESA WorldCover，函数会先初始化 Earth Engine。离线时初始化失败，来源被改成 OpenStreetMap，末尾的未知来源检查再也走不到。

实测：Earth Engine 不可用时，`land_cover_source="NotARealLandCover"` 开始下载 OSM 地表覆盖，而不是立刻失败。已有测试 `test_unknown_land_cover_source_raises_value_error` 把 `initialize_earth_engine` 模拟成成功，所以没有覆盖这条离线路径。

已知来源在 Earth Engine 不可用时回退 OSM 的行为需要保留，例如 `ESRI 10m Annual Land Cover`。

## 决策

- 未知 `land_cover_source` 在初始化 Earth Engine 之前抛出 `ValueError`，并列出支持的来源名。
- 已知来源在 Earth Engine 不可用时仍回退到 OpenStreetMap。
- `get_voxcity` 与 `get_voxcity_CityGML` 都走同一网格函数，因此同样立刻失败。

## 后果

- 拼错地表覆盖来源会立刻失败，不再得到一份看起来成功的 OSM 网格。
- 依赖未知名字自动改用 OSM 的调用需要改成显式 `land_cover_source="OpenStreetMap"`。
