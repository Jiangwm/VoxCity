# 0093 空树木表返回与模型同形状的零冠层

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V93

## 背景与问题

`create_canopy_grids_from_tree_gdf` 在树木表为空或为 `None` 时返回两个一维空数组。OpenStreetMap 空树木下载已经改成按矩形和网格尺寸返回全 0 冠层，GeoDataFrame 路径没有同样处理。

实测：
- `get_canopy_height_grid(..., "GeoDataFrame", tree_gdf=空表)` 得到形状 `(0,)`。
- `get_voxcity(..., canopy_height_source="GeoDataFrame", parallel_download=False)` 在体素合成时断言各网格形状一致，直接失败。
- 默认并行下载时，流水线把形状不一致当成静态冠层回退。土地覆盖全是 Tree 时，空树木表被修成 10 m 静态冠层。

## 决策

- 空树木表和 `None` 都按矩形与 `meshsize` 返回全 0 的顶高、底高网格，形状与有树木时相同。
- 有树木时的栅格化不变。
- 原先断言空表返回长度为 0 的测试改为断言正确网格形状。这两条断言记录的是已验证的错误形状。

## 后果

- 空的 GeoDataFrame 冠层可以完成顺序生成，结果是零冠层。
- 并行生成不再把空树木表修成土地覆盖上的静态树高。
