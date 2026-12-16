# 0043 太阳辐射入口函数对未知关键字参数发出警告

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V43

## 背景与问题

ADR 0034/0035 已为生成器和可见性入口加上未知 kwargs 警告。太阳辐射入口（CPU 8 个、GPU 13 个）同样通过 `**kwargs` 接收大部分选项，拼错的键（如 `view_point_heigth`、`end_tme`）会被静默丢弃，结果看起来"正常"但实际用的是默认值。

难点在于转发链：global → direct/diffuse → SVF（可见性）→ OBJ 导出；cumulative/EPW 包装函数又会用 `kwargs.copy()`、`dict(kwargs)`、`{k: v for k, v in kwargs.items() if ...}`、`.update()` 复制改写后再转发，还有把选项字典按位置参数传给 `_export_map_to_obj` 的情况。只看函数本身读取的键，必然产生误报。

## 决策

- 新增 `tests/kwargs_harvest.py`：基于 AST 的跨模块收集器。它解析相对导入，沿 `**kwargs` 转发和"字典按位置参数传递"继续追踪，识别上述别名写法和 `for k in ("a", "b"): kwargs[k]` 这类常量循环，并把被转发函数的具名参数也算作可接受的键。遇到无法追踪的用法时报告 opaque，不做猜测。
- 21 个入口的转发闭包全部可以完整分析（opaque 和 unresolved 都为空），因此全部接入：每个函数的第一条语句调用共享的 `warn_unknown_kwargs(name, kwargs, _<NAME>_KWARGS)`，在 kwargs 被复制或 pop 之前执行。已知键集合是写在源码里的 frozenset 字面量（由收集器生成）。
- 沿用 ADR 0035 的策略：只警告不报错（UserWarning，stacklevel 指向用户调用处，附带 difflib "Did you mean"）；直接调用者属于 `voxcity.*` 时跳过，因此 global→direct、cumulative→diffuse 等内部转发不会产生噪声，只在用户直接调用的那一层检查一次。
- 防漂移：测试要求对每个入口都满足"收集结果 == 常量"（严格相等，键增减都会让测试失败）、opaque 为空，且检查调用必须是函数体第一条语句。以后有人用收集器看不懂的方式使用 kwargs，测试会失败，迫使其复审本 ADR。

遵循的最佳实践：快速失败但不破坏兼容（警告而非异常），单一事实来源（共享 helper + 静态收集，防漂移测试代替手工维护），以及"在边界校验输入"（只在公开入口校验，内部转发不重复校验）。

## 风险与取舍

- 静态收集可能漏掉通过 `getattr`、动态键名等方式读取的键。目前闭包中不存在这类用法，若将来出现会被判定为 opaque，从而让测试失败。
- 已知集合偏宽：被转发函数的具名参数也算已知，这样宁可漏报也不误报。
- 行为变化：V36 测试 `test_cpu_diffuse_irradiance_does_not_warn_through_svf` 由测试代码直接调用 diffuse 并传入 `start_time`（模拟 cumulative 的转发）。原断言是"完全没有警告"，现在改为"SVF 层不警告，并且 diffuse 层恰好报告一次 `start_time`"。原测试的意图（SVF 内部转发不误报）保持不变，断言更精确；真实的 cumulative→diffuse 路径在新测试中断言完全无警告。
- 开销：每次调用做一次集合差运算；内部调用只有存在未知键时才查看一次栈帧。global_solar 基准指纹不变（496e695c775ca19b）。

## 结果

- `tests/test_unknown_kwargs_solar.py`（46 个测试）：
  - 21×2 个参数化测试：防漂移，以及检查调用位于函数体首位；
  - CPU 拼写错误的提示内容、warning 类别和指向位置；
  - 已知键与内部转发不产生警告，且未知键不改变结果；
  - CPU cumulative 的真实转发不产生警告，而 `end_tme` 会得到提示；
  - GPU 地面函数的对应行为。
- 在全量测试中把该警告升级为错误运行了一遍：除上面说明的那个 V36 测试外，没有任何现有测试触发该警告，说明不存在误报。
