# 0128 土地覆盖 GeoJSON 缺少几何或 class 时给出明确错误

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V128

## 背景与问题

土地覆盖 GeoDataFrame 栅格化在缺少 `class` 列或几何列时已经抛出 `ValueError`（ADR 0104、ADR 0106）。公开函数 `create_land_cover_polygons` 仍直接读取 GeoJSON 要素的 `geometry.coordinates` 和 `properties.class`。缺少 `class` 时抛出 `KeyError: 'class'`。缺少 `geometry` 时抛出 `KeyError: 'geometry'`。`geometry` 为 `None` 时抛出 `TypeError`。传入 `None` 时抛出 `TypeError: 'NoneType' object is not iterable`。

实测：带几何和 `class` 的要素仍生成 1 个多边形。空列表仍返回空多边形列表。

## 决策

- 输入为 `None` 时，抛出 `ValueError`，说明土地覆盖 GeoJSON 必须是要素列表。
- 要素没有可用几何时，抛出 `ValueError`，说明必须有几何。
- 要素没有 `class` 属性时，抛出 `ValueError`，说明必须有 `class`。
- 带几何和 `class` 的要素，以及空列表，结果不变。

## 后果

- 调用方可以用与土地覆盖栅格化相同的方式捕获缺字段错误。
- 已有完整土地覆盖 GeoJSON 的多边形和空间索引结果不变。
