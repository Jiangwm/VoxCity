# 0046 MagicaVoxel / OBJ 适配器不再吞掉导出失败

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V46

## 背景与问题

`MagicaVoxelExporter.export` 和 `OBJExporter.export` 用宽泛的 `except Exception: pass` 包住了真正的写文件调用。对 `VoxCity` 输入，一旦 `export_magicavoxel_vox` / `export_obj` 失败（磁盘满、权限、网格错误），异常被丢掉，随后因为对象不是 ndarray / MeshCollection，再抛出误导性的 `TypeError`。调用方看到的是“类型不对”，而不是真正的失败原因。

同类写法也出现在 `export_obj` / `export_magicavoxel_vox` 识别 `VoxCity` 的入口：任何异常都被当成“这不是 VoxCity”，然后把模型对象继续当数组用。

这与 ADR 0020 的原则相同：回退可以有，但不能静默。

## 决策

- 适配器先做类型判断，再调用导出函数；导出失败原样抛出。
- `VoxCity` 识别只在 `models` 导入失败时跳过（正常安装不会发生）；属性访问失败不再被吞掉。
- `OBJExporter` 仅在确认输入是 `MeshCollection` 之后才要求可选依赖 `trimesh`，缺少该依赖时给出原来的 `ConfigurationError`，而不是被吞掉后变成 `TypeError`。

## 后果

- 失败信息恢复为真实异常（例如 `OSError`）。
- 成功路径、错误类型检查和 ndarray 输入保持不变。
