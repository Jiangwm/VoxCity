# 架构决策记录（ADR）索引

本目录用 [MADR](https://adr.github.io/madr/) 格式记录 `optimize` 分支上的重要决策，正文用中文。
新增 ADR 时按编号递增，文件名为 `NNNN-简短英文标题.md`，并在下表登记。

| 编号 | 标题 | 状态 | 里程碑 |
|---|---|---|---|
| [0001](0001-record-decisions-and-milestones.md) | 用 ADR 记录决策、按里程碑推进优化 | 已采纳 | V1 |
| [0002](0002-fingerprinted-hotpath-benchmark.md) | 带输出指纹的热点基准脚本 | 已采纳 | V1 |
| [0003](0003-vectorize-network-interpolation.md) | 路网插值改为向量化并缓存坐标转换器 | 已采纳 | V2 |
| [0004](0004-vectorize-precise-cell-polygons.md) | 精确建筑栅格化：网格单元多边形批量构造 | 已采纳 | V3 |
| [0005](0005-overlap-column-extraction.md) | 轮廓重叠合并：用预取列代替逐行 iloc | 已采纳 | V4 |
| [0006](0006-obj-export-greedy-fastpath.md) | OBJ 导出：贪心合并改用 Python 列表并外提循环不变量 | 已采纳 | V5 |
| [0007](0007-rejected-svf-ceiling-early-exit.md) | （否决）天空视域光线在最高实体层之上提前终止 | 已否决 | V5 |
| [0008](0008-vectorize-cell-points-and-boxes.md) | 植被/地形栅格化与网格导出：批量构造点和矩形 | 已采纳 | V6 |
| [0009](0009-rasterio-path-geojson-once.md) | 建筑栅格化（rasterio 路径）：每栋建筑只转换一次 GeoJSON | 已采纳 | V7 |
| [0010](0010-fix-vi-fast-path-jit-typing.md) | 修复视域指数快速路径在 numba JIT 下的类型错误 | 已采纳 | V8 |
| [0011](0011-rejected-batched-pair-intersections.md) | （否决）精确栅格化：批量计算“单元 × 建筑”相交面积 | 已否决 | V9 |
| [0012](0012-batched-point-crown-rasterization.md) | 树点冠层栅格化：按窗口尺寸分批计算 | 已采纳 | V11 |
| [0013](0013-svf-solar-kernels-left-unchanged.md) | （否决）天空视域因子 / 日照内核的专用化改写 | 已否决 | V12 |
| [0014](0014-hourly-cumulative-solar-fastpath.md) | 逐时累计日照：按位置取数组，零 DNI 小时复用零值直射图 | 已采纳 | V14 |
| [0015](0015-scalar-ray-kernel-arguments.md) | 逐面片射线内核传标量，不再每条射线分配数组 | 已采纳 | V15 |
| [0016](0016-rejected-svf-empty-space-skipping.md) | （否决）SVF 射线追踪的层次化空域跳跃 | 已否决 | V16 |
| [0017](0017-voxelizer-replace-nan-flat-pass.md) | 体素化：replace_nan_in_nested 一次扁平遍历 | 已采纳 | V17 |
| [0018](0018-obj-export-batched-greedy-numba.md) | OBJ 导出：numba 贪心网格化加批量顶点去重 | 已采纳 | V18 |
| [0019](0019-svf-3d-tile-empty-space-skipping.md) | （否决）SVF 射线追踪：3D 分块空域跳跃 | 已否决 | V19 |
| [0020](0020-never-silent-fallbacks.md) | 回退路径不再静默：失败一律记 warning | 已采纳 | V20 |
| [0021](0021-building-grid-reprojects-projected-footprints.md) | 建筑高度栅格化：投影坐标系轮廓先转 EPSG:4326 | 已采纳 | V21 |
| [0022](0022-surface-landmark-uv-domain.md) | 地表地标可见性：网格坐标先转回 uv 域 | 已采纳 | V22 |
| [0023](0023-empty-grid-to-gdf.md) | 栅格转 GeoDataFrame：空网格返回空表 | 已采纳 | V23 |
| [0024](0024-coordinate-frame-audit-gpu-landmark-observer.md) | 坐标系审计（CPU 对 GPU）与 GPU 地标观察点修复 | 已采纳 | V24 |
| [0025](0025-exporter-entry-point-fixes.md) | 导出器无测试入口：save_file 建目录、空模型导出 | 已采纳 | V25 |
| [0026](0026-cpu-gpu-semantic-divergences.md) | CPU 与 GPU 模拟器的语义差异登记（不修改） | 已采纳 | V27 |
| [0027](0027-mesh-failures-logged.md) | 地表网格提取与导出失败写入日志 | 已采纳 | V28 |
| [0028](0028-sun-below-horizon-no-direct.md) | 太阳在地平线及以下时直射辐射为 0 | 已采纳 | V29 |
| [0029](0029-gpu-ground-radiation-roof-nan.md) | GPU 地面辐射：不含屋顶时屋顶与水面为 NaN（行为变更） | 已采纳 | V30 |
| [0030](0030-mypy-pass-invalid-rectangle-error.md) | mypy 检查改动模块：修正标注，顶点不足给出明确错误 | 已采纳 | V31 |
| [0031](0031-epw-missing-radiation.md) | EPW 缺测值（9999）与负值不再进入太阳辐射模拟 | 已采纳 | V32 |
| [0032](0032-faster-min-heights-serialization.md) | 加速 min_heights 的 HDF5 序列化/反序列化 | 已采纳 | V33 |
| [0033](0033-min-heights-ragged-tail-fix.md) | min_heights 反序列化：尾元组不得读入下一格 | 已采纳 | V34 |
| [0034](0034-warn-unknown-generator-kwargs.md) | get_voxcity / get_voxcity_CityGML 对未知关键字参数发出警告 | 已采纳 | V35 |
| [0035](0035-warn-unknown-visibility-kwargs.md) | 可视性模拟入口（CPU/GPU）对未知关键字参数发出警告 | 已采纳 | V36 |
| [0036](0036-gpu-svf-kwargs-parity.md) | GPU get_sky_view_factor_map 支持 CPU 版的 N_rays 与仰角范围参数 | 已采纳 | V37 |
| [0037](0037-gpu-visibility-obj-export-and-show-plot.md) | GPU 可视性包装函数：兑现 obj_export，landmark 接受 show_plot | 已采纳 | V38 |
| [0038](0038-keyword-collision-sweep.md) | 清理 "multiple values for keyword argument" 崩溃并加静态防护 | 已采纳 | V39 |
| [0039](0039-grid-to-obj-degenerate-range.md) | 模拟器 obj_export 在 vmin == vmax 时不再崩溃 | 已采纳 | V40 |
| [0040](0040-cpu-view-index-show-plot.md) | CPU get_view_index 支持 show_plot | 已采纳 | V41 |
| [0041](0041-clamp-negative-irradiance-inputs.md) | 太阳辐射 API 的负 DNI/DHI 输入截断为 0 并警告 | 已采纳 | V42 |
| [0042](0042-taichi-reset-invalidates-caches.md) | Taichi 运行时重置时统一作废各模块的字段缓存 | 已采纳 | V42 |
| [0043](0043-solar-unknown-kwargs-warning.md) | 太阳辐射入口函数对未知关键字参数发出警告 | 已采纳 | V43 |
| [0044](0044-envimet-model-description-and-unknown-kwargs.md) | ENVI-met 导出兑现 model_description，并对未知关键字参数发出警告 | 已采纳 | V44 |
| [0045](0045-exporter-unknown-kwargs-warning.md) | 其余导出器对未知关键字参数发出警告 | 已采纳 | V45 |
| [0046](0046-exporter-adapters-propagate-failures.md) | MagicaVoxel / OBJ 适配器不再吞掉导出失败 | 已采纳 | V46 |
| [0047](0047-voxel-ram-limit-raises.md) | max_voxel_ram_mb 超限时真正抛出 MemoryError | 已采纳 | V47 |
| [0048](0048-citygml-crs-conversion-raises.md) | CityGML 路径的 CRS 转换失败不再被吞掉 | 已采纳 | V48 |
| [0049](0049-citygml-honours-voxelizer-kwargs.md) | CityGML 路径兑现 voxel_dtype 与 max_voxel_ram_mb | 已采纳 | V49 |
| [0050](0050-citygml-canopy-mask-and-target-shape.md) | CityGML 路径兑现树冠建筑掩膜与 target_voxel_shape | 已采纳 | V50 |
| [0051](0051-cityles-under-tree-code-raises.md) | CityLES 的 under_tree_cityles_code 非法时不再静默回退 | 已采纳 | V51 |
| [0052](0052-save-selected-sources-before-hdf5.md) | get_voxcity 在保存 HDF5 之前写入 selected_sources | 已采纳 | V52 |
| [0053](0053-target-voxel-shape-raises.md) | target_voxel_shape 规范化失败时不再吞掉异常 | 已采纳 | V53 |
| [0054](0054-citygml-save-selected-sources.md) | CityGML 在保存 HDF5 之前写入 selected_sources | 已采纳 | V54 |
| [0055](0055-mapvis-draws-grids-on-map.md) | mapvis 重新把生成网格画到底图上 | 已采纳 | V55 |
| [0056](0056-unknown-land-cover-source-raises.md) | 未知地表覆盖来源不再让 CityLES 把整图写成代码 4 | 已采纳 | V56 |
| [0057](0057-citygml-source-extras.md) | CityGML extras 补上与 pipeline 相同的来源字段 | 已采纳 | V57 |
| [0058](0058-class-priority-unknown-source-raises.md) | get_class_priority 对未支持来源不再返回 None | 已采纳 | V58 |
| [0059](0059-cli-generate-no-plots-quiet.md) | CLI generate 不再画网格图，`-q` 真正安静 | 已采纳 | V59 |
| [0060](0060-generator-quiet-print-class-info.md) | 生成入口兑现 quiet 与 print_class_info | 已采纳 | V60 |
| [0061](0061-unknown-building-source-raises.md) | 未知建筑来源改为抛出 ValueError | 已采纳 | V61 |
| [0062](0062-unknown-canopy-dem-source-raises.md) | 未知树冠与 DEM 来源改为抛出 ValueError | 已采纳 | V62 |
| [0063](0063-generator-quiet-save-print.md) | 生成入口的 quiet 同时关掉默认保存提示 | 已采纳 | V63 |
| [0064](0064-reverse-geocoder-verbose-false.md) | 国家查询关闭 reverse_geocoder 的加载打印 | 已采纳 | V64 |
| [0065](0065-osm-canopy-grid-and-citygml.md) | OpenStreetMap 树冠在网格函数和 CityGML 路径真正下载树木 | 已采纳 | V65 |
| [0066](0066-citygml-osm-tree-gdf-extras.md) | CityGML 的 OpenStreetMap 树冠把树木表写入 extras | 已采纳 | V66 |
| [0067](0067-geodataframe-canopy-tree-gdf-extras.md) | GeoDataFrame 树冠把树木表写入 extras | 已采纳 | V67 |
| [0068](0068-unknown-land-cover-source-raises.md) | 未知地表覆盖来源在回退 OSM 之前抛出 ValueError | 已采纳 | V68 |
| [0069](0069-complementary-raster-valueerror-propagates.md) | 互补建筑栅格的 ValueError 不再被吞掉 | 已采纳 | V69 |
| [0070](0070-osm-downloader-quiet.md) | OpenStreetMap 下载器兑现 quiet | 已采纳 | V70 |
| [0071](0071-citygml-loader-quiet.md) | CityGML 加载器兑现 quiet | 已采纳 | V71 |
| [0072](0072-empty-osm-land-cover-class-column.md) | 空的 OpenStreetMap 土地覆盖保留 class 列 | 已采纳 | V72 |
| [0073](0073-mbfp-oemj-quiet.md) | Microsoft 建筑轮廓和 OpenEarthMapJapan 下载兑现 quiet | 已采纳 | V73 |
| [0074](0074-empty-mbfp-height-column.md) | 空的 Microsoft 建筑轮廓保留 height 列 | 已采纳 | V74 |
| [0075](0075-empty-osm-buildings-geometry.md) | 空的 OpenStreetMap 建筑下载保留几何列 | 已采纳 | V75 |
| [0076](0076-overture-quiet.md) | Overture 建筑合并诊断兑现 quiet | 已采纳 | V76 |
| [0077](0077-missing-building-coverage.md) | 建筑数据源无覆盖时返回空建筑网格 | 已采纳 | V77 |
| [0078](0078-citygml-vegetation-tree-gdf.md) | CityGML 植被写入树木编辑器 extras | 已采纳 | V78 |
| [0079](0079-citygml-complementary-output-dir.md) | CityGML 互补建筑下载使用调用方的 output_dir | 已采纳 | V79 |
| [0080](0080-eubucco-quiet-logging.md) | EUBUCCO 下载兑现 quiet，导入时不再改全局 logging | 已采纳 | V80 |
| [0081](0081-gee-landcover-quiet.md) | Earth Engine 土地覆盖导出兑现 quiet | 已采纳 | V81 |
| [0082](0082-gsi-dem-quiet.md) | GSI DEM 下载兑现 quiet | 已采纳 | V82 |
| [0083](0083-building-raster-quiet.md) | 建筑栅格化的缺高度统计兑现 quiet | 已采纳 | V83 |
| [0084](0084-ocean-detection-quiet.md) | 海洋检测进度日志兑现 quiet | 已采纳 | V84 |
| [0085](0085-gpkg-quiet.md) | GeoPackage 打开日志兑现 quiet | 已采纳 | V85 |
| [0086](0086-complement-height-quiet.md) | 互补建筑高度赋值日志兑现 quiet | 已采纳 | V86 |
| [0087](0087-gsi3d-quiet.md) | GSI 3D Basic Map 建筑计数日志兑现 quiet | 已采纳 | V87 |
| [0088](0088-download-file-quiet.md) | 文件下载成功和重试日志兑现 quiet | 已采纳 | V88 |
| [0089](0089-download-cache-quiet.md) | 下载缓存进度日志兑现 quiet | 已采纳 | V89 |
| [0090](0090-overpass-quiet.md) | Overpass 重试和失败尝试日志兑现 quiet | 已采纳 | V90 |
| [0091](0091-aws-opendata-quiet.md) | AWS Open Data 无瓦片进度日志兑现 quiet | 已采纳 | V91 |
| [0092](0092-missing-building-height-column.md) | 缺少 height 列的建筑轮廓按缺失高度处理 | 已采纳 | V92 |
| [0093](0093-empty-tree-gdf-canopy-shape.md) | 空树木表返回与模型同形状的零冠层 | 已采纳 | V93 |
| [0094](0094-auto-select-country-quiet.md) | 自动选源的国家检测日志兑现 quiet | 已采纳 | V94 |
| [0095](0095-parallel-canopy-repair-quiet.md) | 并行冠层修复进度日志兑现 quiet | 已采纳 | V95 |
| [0096](0096-update-empty-tree-gdf-clears-canopy.md) | 用空树木表替换时清空冠层 | 已采纳 | V96 |
| [0097](0097-empty-terrain-gdf-flat-dem.md) | 缺失地形返回与模型同形状的平坦 DEM | 已采纳 | V97 |
| [0098](0098-citygml-missing-buildings-empty-grid.md) | CityGML 无建筑时返回空建筑网格 | 已采纳 | V98 |
| [0099](0099-gpkg-preserve-building-id.md) | GeoPackage 已有建筑 id 时予以保留 | 已采纳 | V99 |
| [0100](0100-multipolygon-landmark-lookup.md) | 多部件建筑轮廓可以选为地标 | 已采纳 | V100 |
| [0101](0101-multipolygon-geotiff-complement-height.md) | 互补栅格为多部件建筑补高度 | 已采纳 | V101 |
| [0102](0102-multipolygon-building-editor-removal.md) | 建筑编辑器框选删除包含多部件轮廓 | 已采纳 | V102 |
| [0103](0103-multipolygon-building-polygon-display.md) | 多边形绘制地图显示多部件建筑轮廓 | 已采纳 | V103 |
| [0104](0104-landcover-gdf-missing-class.md) | 土地覆盖表缺少 class 列时给出明确错误 | 已采纳 | V104 |
| [0105](0105-building-gdf-missing-geometry.md) | 建筑表缺少几何列时给出明确错误 | 已采纳 | V105 |
| [0106](0106-landcover-gdf-missing-geometry.md) | 土地覆盖表缺少几何列时给出明确错误 | 已采纳 | V106 |
| [0107](0107-veg-dem-gdf-missing-geometry.md) | 植被和地形表缺少几何列时给出明确错误 | 已采纳 | V107 |
| [0108](0108-update-gdf-missing-geometry.md) | 更新模型时缺少几何列给出明确错误 | 已采纳 | V108 |
| [0109](0109-citygml-gdf-missing-geometry.md) | CityGML 表缺少几何列时给出明确错误 | 已采纳 | V109 |
| [0110](0110-landmark-gdf-missing-geometry.md) | 地标查询缺少几何列时给出明确错误 | 已采纳 | V110 |
| [0111](0111-building-map-gdf-missing-geometry.md) | 建筑地图和编辑器缺少几何列时给出明确错误 | 已采纳 | V111 |
| [0112](0112-create-tree-editor-kwargs.md) | 树木编辑器便捷入口按关键字打开编辑器 | 已采纳 | V112 |
| [0113](0113-tree-editor-gdf-missing-geometry.md) | 树木编辑器缺少几何列时给出明确错误 | 已采纳 | V113 |
| [0114](0114-landcover-editor-gdf-missing-geometry.md) | 土地覆盖编辑器和建筑 GeoJSON 缺少几何列时给出明确错误 | 已采纳 | V114 |
| [0115](0115-complement-height-gdf-missing-geometry.md) | 互补高度提取缺少几何列时给出明确错误 | 已采纳 | V115 |
| [0116](0116-overlap-gdf-missing-geometry.md) | 建筑重叠合并缺少几何列时给出明确错误 | 已采纳 | V116 |
| [0117](0117-visualizer-gdf-missing-geometry.md) | 底图可视化缺少几何列时给出明确错误 | 已采纳 | V117 |
| [0118](0118-conversion-gdf-missing-geometry.md) | 建筑 GeoJSON 转换缺少几何列时给出明确错误 | 已采纳 | V118 |
| [0119](0119-network-gdf-missing-geometry.md) | 路网取值缺少几何列时给出明确错误 | 已采纳 | V119 |
| [0120](0120-landmark-gdf-missing-id.md) | 地标查询在缺少 id 列时使用行号 | 已采纳 | V120 |
| [0121](0121-conversion-gdf-missing-height.md) | 建筑 GeoJSON 转换缺少 height 列时给出明确错误 | 已采纳 | V121 |
| [0122](0122-fetch-elevations-missing-geometry.md) | 高程空间连接缺少几何列时给出明确错误 | 已采纳 | V122 |
| [0123](0123-network-gdf-missing-value.md) | 路网取值缺少 value 列时给出明确错误 | 已采纳 | V123 |
| [0124](0124-fetch-elevations-missing-value.md) | 高程空间连接缺少高程列时给出明确错误 | 已采纳 | V124 |
| [0125](0125-visualizer-gdf-missing-value.md) | 底图可视化缺少取值列时给出明确错误 | 已采纳 | V125 |
| [0126](0126-merge-gdf-missing-geometry.md) | 建筑表合并缺少几何列时给出明确错误 | 已采纳 | V126 |
| [0127](0127-conversion-gdf-missing-geometry.md) | 通用 GeoJSON 转换缺少几何列时给出明确错误 | 已采纳 | V127 |
| [0128](0128-land-cover-polygons-missing-fields.md) | 土地覆盖 GeoJSON 缺少几何或 class 时给出明确错误 | 已采纳 | V128 |
| [0129](0129-filter-buildings-missing-geometry.md) | 建筑 GeoJSON 过滤缺少几何时给出明确错误 | 已采纳 | V129 |
| [0130](0130-geojson-to-gdf-none-input.md) | GeoJSON 转表缺少要素列表时给出明确错误 | 已采纳 | V130 |
| [0131](0131-drawn-polygon-missing-vertices.md) | 绘制多边形选建筑缺少 vertices 时给出明确错误 | 已采纳 | V131 |
| [0132](0132-landmark-none-point.md) | 地标点查询缺少坐标对时给出明确错误 | 已采纳 | V132 |
| [0133](0133-gz-loader-none-paths.md) | 压缩 GeoJSON 加载缺少路径列表时给出明确错误 | 已采纳 | V133 |
| [0134](0134-filter-buildings-none-box.md) | 建筑 GeoJSON 过滤缺少包围盒时给出明确错误 | 已采纳 | V134 |
| [0135](0135-polygon-vertices-missing-fields.md) | 绘制多边形取顶点缺少字段时给出明确错误 | 已采纳 | V135 |
| [0136](0136-merge-none-id-columns.md) | 建筑表合并缺少 ID 列列表时给出明确错误 | 已采纳 | V136 |
| [0137](0137-geotiff-none-path.md) | 互补 GeoTIFF 高度提取缺少路径时给出明确错误 | 已采纳 | V137 |
| [0138](0138-gpkg-none-path.md) | GeoPackage 加载缺少路径时给出明确错误 | 已采纳 | V138 |
| [0139](0139-conversion-none-rectangle.md) | 建筑 GeoJSON 转换缺少矩形顶点时给出明确错误 | 已采纳 | V139 |
