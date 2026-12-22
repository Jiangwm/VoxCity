# 0094 自动选源的国家检测日志兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V94

## 背景与问题

`get_voxcity` 在调用方省略任一数据源时，会调用 `auto_select_data_sources`。该函数总会记录：

```
Detected country for ROI center (lon, lat): Japan
```

`get_voxcity(..., quiet=True)` 已经关掉“Auto-selecting data sources”和“Selected data sources”，但这条国家检测仍是 INFO。命令行 `-q` 的说明是只打印警告和错误。

实测：省略 `canopy_height_source` 后，`get_voxcity(..., quiet=True)` 仍写出上述国家检测日志。直接调用 `auto_select_data_sources` 也会写出同一条日志。

## 决策

- `auto_select_data_sources` 增加 `quiet=False`。`quiet=True` 时不写国家检测日志。
- `get_voxcity` 把已有的 `quiet` 传给自动选源。
- 数据源覆盖不足的 `UserWarning` 仍保留。

默认值不变：不传 `quiet` 时，仍记录检测到的国家。

## 后果

- 安静生成在自动选源时，不再漏出国家检测进度日志。
- 直接调用 `auto_select_data_sources(..., quiet=True)` 也可以关掉这条日志。
