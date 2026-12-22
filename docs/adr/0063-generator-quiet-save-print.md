# 0063 生成入口的 quiet 同时关掉默认保存提示

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V63

## 背景与问题

V59 给 `save_voxcity` / `save_h5` 加了 `quiet=`，CLI 的 `-q` 会把它传下去。V60 让 `get_voxcity` 和 `get_voxcity_CityGML` 在 `quiet=True` 时关掉选源、下载和体素化日志。

两个生成入口默认 `save_voxcity_data=True`，保存时仍调用 `save_voxcity(save_path, city)`，没有把 `quiet` 传进去。实测 `get_voxcity(..., quiet=True, save_voxcity_data=True)` 仍打印 `VoxCity results saved to ...`。

## 决策

- `get_voxcity` 和 `get_voxcity_CityGML` 调用 `save_voxcity` 时传入当前的 `quiet`。
- 不传 `quiet` 时，保存提示与改前相同。
- 保存文件本身的内容和路径不变。

## 后果

- Python 调用方设置 `quiet=True` 后，默认 HDF5 保存不再往标准输出写确认行。
- 直接调用 `save_voxcity` 的行为不变。
