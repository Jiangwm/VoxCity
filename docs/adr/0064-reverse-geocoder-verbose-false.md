# 0064 国家查询关闭 reverse_geocoder 的加载打印

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V64

## 背景与问题

`get_country_name` 和 Nominatim 失败后的离线回退都会调用 `reverse_geocoder.search(..., mode=1)`。该库的 `verbose` 默认是 `True`，第一次加载城市表时向标准输出打印 `Loading formatted geocoded file...`。

`get_voxcity` 在选定来源后总会做覆盖范围检查，因此即使用户已经指定全部来源，并且传入 `quiet=True`、`save_voxcity_data=False`，标准输出仍会出现这行第三方加载提示。实测如此。

## 决策

- 两处 `rg.search` 都传入 `verbose=False`。
- 国家查询的返回值、缓存和失败回退不变。

## 后果

- 生成入口和直接调用 `get_country_name` 时，不再把 reverse_geocoder 的加载进度打到标准输出。
- `quiet=True` 的生成调用不再被这行第三方打印打断。
