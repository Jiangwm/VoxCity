# 0071 CityGML 加载器兑现 quiet

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V71

## 背景与问题

V60 让 `get_voxcity_CityGML(..., quiet=True)` 关掉自己的 info 日志，并把 `quiet` 传给体素化器。加载 CityGML 发生在这之前。

`load_buid_dem_veg_from_citygml` 没有 `quiet` 参数。实测：对一个空的 `udx/bldg` 目录调用 `get_voxcity_CityGML(..., quiet=True)`，仍打印 `Found 0 CityGML files to process`，tqdm 仍写出 `Processing files`。V60 的测试把加载器换成了空返回，因此没看到这些打印。

同一条加载路径还会打印解压成功、地形/植被提取计数和每个文件的处理摘要。

## 决策

- `load_buid_dem_veg_from_citygml` 以及它调用的解压、解析函数增加 `quiet=False`。
- `quiet=True` 时不打印进度，并关闭 tqdm 进度条。
- 警告和错误仍打印，例如找不到文件、解析失败、SSL 失败。
- `get_voxcity_CityGML` 在加载前读取 `quiet` 并传给加载器。

默认值不变：不传 `quiet` 时，打印与改前相同。

## 后果

- `quiet=True` 的 CityGML 生成不再被加载进度打断。
- 直接调用加载器的代码默认仍看到原来的进度行。
