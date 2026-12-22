# 0058 get_class_priority 对未支持来源不再返回 None

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V58

## 背景与问题

`get_class_priority` 的文档写明返回“类名到优先级的字典”，但实现只处理 `Standard` 和 `OpenStreetMap`。其他来源会落到函数末尾，隐式返回 `None`。

`create_land_cover_grid_from_gdf_polygon` 拿到优先级表后立刻调用 `class_priority.get(...)`。实测传入 `Urbanwatch` 或 `ESA WorldCover`：

```
AttributeError: 'NoneType' object has no attribute 'get'
```

生成器目前只对 OpenStreetMap 走这条 GDF 栅格化路径，所以默认下载不受影响。直接调用公开栅格函数、或以后把其他矢量来源接到这条路径时，会得到一个看不出原因的 AttributeError。

## 决策

- `get_class_priority` 对没有优先级表的来源抛出 `ValueError`，并写明目前只支持 `Standard` 和 `OpenStreetMap`。
- `Standard` 与 `OpenStreetMap` 的既有优先级表不变。
- 栅格函数不再单独包一层 try/except；错误从 `get_class_priority` 原样传出。

## 后果

- 未支持来源会得到明确的 `ValueError`，不再是 `NoneType.get`。
- 现有 OpenStreetMap / Standard 栅格结果不变。
