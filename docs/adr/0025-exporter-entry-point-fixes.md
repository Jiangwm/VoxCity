# 0025 导出器无测试入口：两个小缺陷修复

- 状态：已采纳（修复已验证的 bug）
- 日期：2026-12-16

## 背景

给 ENVI-met、CityLES、MagicaVoxel、NetCDF→OBJ 导出器中没有测试的公开入口写离线特征测试时发现两个问题：

1. `envimet.save_file` 的文档写明“父目录不存在时会创建”，实际直接 `open`，目录不存在时抛 FileNotFoundError。`export_inx` 自己先建了目录所以没暴露，但直接调用 save_file 的用户会踩到。
2. `magicavoxel.export_large_voxel_model` 对零尺寸数组不产生任何分块，循环体从未执行，`return value_mapping, palette` 抛 UnboundLocalError。

## 决策

1. save_file 在写文件前对非空父路径调用 `os.makedirs(..., exist_ok=True)`，与文档一致。已有目录和覆盖写行为不变。
2. export_large_voxel_model 在循环前用与 `numpy_to_vox` 完全相同的方式构造 palette 与 value_mapping（两者只依赖 color_map，结果确定），零分块时直接返回。非空输入的返回值不变。

## 结果

- tests/test_exporters_untested_entry_points.py：11 个用例覆盖 envimet 矩阵序列化（北在前、四舍五入）、save_file、CityLES 的 dem/vmap/lonlat/土地覆盖转换、MagicaVoxel 分块与映射、NetCDF→OBJ 缺少 scikit-image 时的明确报错。修复前 2 个失败。
- 本机未安装 scikit-image，NetCDF→OBJ 的等值面主路径无法离线测试；按“不加重运行时依赖”的规则不安装。

## 遵循的最佳实践

实现与文档契约保持一致；对退化输入（零尺寸）返回同构结果而不是在尾部抛出无关异常。
