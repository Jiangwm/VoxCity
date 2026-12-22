# 0044 ENVI-met 导出兑现 model_description，并对未知关键字参数发出警告

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V44

## 背景与问题

README、`create_xml_content` 的文档字符串、集成测试和示例都把模型说明写成 `model_description`。实现却读取拼错的 `model_desctiption`，因此按文档传入的说明从未写入 INX，文件里一直是占位符 `[Enter model desctription]`。这是已验证的缺陷：调用方以为写进去了，下游 ENVI-met 看到的仍是默认文本。

同一组入口（`export_inx`、`create_xml_content`、`generate_edb_file`、`EnvimetExporter.export`）也通过 `**kwargs` 读选项。拼错的键（例如 `author_nme`）以前会被静默丢掉，和 ADR 0034/0035/0043 处理的是同一类问题。

## 决策

- `create_xml_content` 优先读取文档中的 `model_description`；仅当它缺失或为 `None` 时，再接受历史拼写 `model_desctiption`，避免已经按错误键名调用的代码突然失效。两者都给时，文档名获胜。
- 默认占位符改为正确拼写的 `[Enter model description]`。
- 上述公开入口在改动 kwargs 之前调用共享的 `warn_unknown_kwargs`。只警告、不抛错；直接调用方属于 `voxcity.*` 时跳过，因此 `export_inx` → `create_xml_content` 以及适配器 → `export_inx` 不会重复报警。`EnvimetExporter.export` 自己检查一次，因为内部转发会被跳过。
- 已知键集合由 `tests/kwargs_harvest.py` 从转发链收集，测试要求与源码中的 frozenset 严格相等。`export_inx` 把剩余 kwargs 转给 `create_xml_content`，因此后者的具名参数也算已知（与 ADR 0043 相同：宁可漏报也不误报）。

## 后果

- 按 README 传入 `model_description=` 后，INX 中会出现该说明。
- 未知键会得到带 "Did you mean" 的 `UserWarning`，导出结果仍按忽略该键继续。
- 默认 INX 占位符文本变化；依赖旧占位符字符串的外部比对需要更新。仓库内没有测试锁定旧字符串。
