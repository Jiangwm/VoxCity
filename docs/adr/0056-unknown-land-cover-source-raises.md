# 0056 未知地表覆盖来源不再让 CityLES 把整图写成代码 4

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V56

## 背景与问题

`get_land_cover_classes` 只处理已知来源。传入未知名字时，函数末尾直接 `return land_cover_classes`，实际抛出 `UnboundLocalError`。

CityLES 的 `_build_index_to_cityles_map` 用宽泛 `except Exception` 吃掉这个错误，返回空映射。`export_landuse` 对找不到的索引一律写成 CityLES 代码 4。实测同一张 OpenStreetMap 网格：

- 来源 `OpenStreetMap`：`[[10, 10], [5, 9]]`
- 来源 `NotASource`：整图都是 `4`

调用方拿到的是一份看起来成功、类别却全错的 `landuse.txt`。

PALM 对未知来源另有回退到 OpenStreetMap 类别顺序的既有测试，这次不改那条路径。PALM 捕获的仍是异常，只是异常类型从 `UnboundLocalError` 变成 `ValueError`。

## 决策

- `get_land_cover_classes` 对未知来源抛出 `ValueError`，并列出支持的来源名。
- CityLES 不再吞掉这个错误；未知来源的导出直接失败。
- 已知来源的映射与导出结果不变。

## 后果

- 拼错或未支持的地表覆盖来源会立刻失败，不再生成全是代码 4 的 CityLES 土地利用图。
- 依赖 `UnboundLocalError` 的外部代码需要改为捕获 `ValueError`。仓库内 PALM 回退仍然有效。
