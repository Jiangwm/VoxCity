# 0052 get_voxcity 在保存 HDF5 之前写入 selected_sources

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V52

## 背景与问题

`get_voxcity` 默认 `save_voxcity_data=True`，会把模型写到 `voxcity.h5`。`extras['selected_sources']` 里记着最终数据源和 `building_complement_height`。`update_voxcity` 在自动重建建筑网格时读取这个互补高度，缺省才退回 10 m。CLI 的 `voxcity info` 也优先打印 `selected_sources`。

原先这段 extras 写在 `save_voxcity` 之后，注释还写明“只存在于内存对象”。默认保存出来的文件没有 `selected_sources`。调用方拿到的返回值是完整的，重新加载后互补高度丢失。写入过程还被 `except Exception: pass` 包住，extras 赋值失败时也会静默跳过。

CLI 路径先 `save_voxcity_data=False` 再自行保存返回对象，所以不受影响。受影响的是直接调用 `get_voxcity` 的默认保存。

## 决策

- 先写入 `selected_sources` 和 `rotation_angle`，再按原规则保存。
- 去掉包住 extras 赋值的宽泛 except；赋值失败应暴露出来。
- 返回对象上的字段与改前相同。

## 后果

- 默认保存的 HDF5 带有 `selected_sources`，重新加载后 `update_voxcity` 能读到原来的互补高度。
- 关闭保存时，返回对象的 extras 不变。
