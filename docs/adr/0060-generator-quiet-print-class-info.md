# 0060 生成入口兑现 quiet 与 print_class_info

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V60

## 背景与问题

`quiet` 和 `print_class_info` 都在 `_KNOWN_GENERATOR_KWARGS` 里，未知参数警告不会响。网格下载函数会读 `quiet`，CityGML 路径在 V49 也会把 `print_class_info` 传给体素化器。

实测仍有三处漏接：

1. `get_voxcity_CityGML(..., quiet=True)` 仍打出 `Creating building height grid`，体素化器也继续打 `Generating 3D voxel data` 和类别说明。CityGML 调用 `generate_combined` 时没有传 `quiet`。
2. `VoxCityPipeline.run` 调用 `generate_combined` 时既不传 `print_class_info` 也不传 `quiet`。因此 `get_voxcity(..., print_class_info=False)` 仍会打印体素类别说明。
3. `get_voxcity` 在选定数据源后无条件打 `Selected data sources`，不看 `quiet`。

## 决策

- CityGML 自己的 info 日志在 `quiet=True` 时不写；并把 `quiet` 传给 `generate_combined`。
- pipeline 把 `print_class_info` 和 `quiet` 传给 `generate_combined`。
- 体素化器在 `quiet=True` 时不写生成进度、类别说明和网格尺寸。
- `get_voxcity` 的自动选源、已选数据源、目标体素形状日志在 `quiet=True` 时不写。

默认值不变：不传这些参数时，日志与改前相同。

## 后果

- 两个生成入口对 `quiet` / `print_class_info` 的行为对齐。
- 警告和错误日志不受影响。
