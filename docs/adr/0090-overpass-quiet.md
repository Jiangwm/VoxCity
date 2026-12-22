# 0090 Overpass 重试和失败尝试日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V90

## 背景与问题

OpenStreetMap 建筑、土地覆盖和树木下载都走 `_fetch_overpass_with_retry`。某个镜像返回 HTTP 500 后，它会记录：

```
Overpass attempt failed: server error (HTTP 500) from ...
```

重试等待、限流、超时和端点不可达也走 INFO。V70 已经关掉土地覆盖和树木下载自己的进度打印，但没有把 `quiet` 传给 Overpass 重试。建筑加载函数现在有 `quiet`，同样没有传下去。

实测：第一个 Overpass 镜像返回 500、第二个镜像成功后，`get_building_height_grid(..., "OpenStreetMap", quiet=True)` 仍写出上述失败尝试日志。

## 决策

- `_fetch_overpass_with_retry` 增加 `quiet=False`。`quiet=True` 时不写重试等待和失败尝试进度。
- OpenStreetMap 建筑、土地覆盖和树木加载把已有的 `quiet` 传下去。
- 全部端点都失败时抛出的错误仍保留。

默认值不变：不传 `quiet` 时，仍记录原来的 Overpass 重试进度。

## 后果

- `quiet=True` 的 OSM 下载在镜像失败后换下一个端点时，不再漏出失败尝试日志。
- 直接调用 `_fetch_overpass_with_retry` 时，也可以用 `quiet=True` 关掉这些日志。
