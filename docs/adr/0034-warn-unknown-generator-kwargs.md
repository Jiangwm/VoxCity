# 0034 get_voxcity / get_voxcity_CityGML 对未知关键字参数发出警告

- 状态：已采纳
- 日期：2026-12-16
- 里程碑：V35

## 背景与问题

`get_voxcity` 和 `get_voxcity_CityGML` 用 `**kwargs` 接收几十个选项，再分组转给 pipeline 和各个 grid 构建函数，由下游各自 `kwargs.get(...)` 读取。没有人读取的键会被静默丢弃。V33 剖析时我自己就踩了坑：传了 `save_voxcity=False`，正确名字是 `save_voxcity_data`，结果仍然写出了 `voxcity.h5`，而且没有任何提示。

## 决策

- 在 `generator/api.py` 里维护 `_KNOWN_GENERATOR_KWARGS`：包括 `voxcity.generator` 下所有通过 `kwargs.get/pop/[]` 或 `"x" in kwargs` 读取的键、get_voxcity 的分组键，以及接收转发 kwargs 的 grid 函数的命名参数。
- 两个入口在函数开头对不在集合中的每个键调用一次 `warnings.warn(..., UserWarning, stacklevel=3)`，警告指向调用方所在的行；用 `difflib.get_close_matches` 给出 "Did you mean ..." 建议。
- **只警告，不抛错**：现有调用方即使带着多余的键也能照常运行；需要严格模式的用户可以用 `warnings.filterwarnings("error", ...)` 自行升级为异常。
- 防漂移：测试用同一条正则扫描 `voxcity.generator` 的源码，断言所有被读取的键都在集合内。以后新增 `kwargs.get("x")` 却忘了登记，测试会失败，避免误报。
- 范围：只覆盖这两个顶层入口。`get_*_grid` 会收到 pipeline 转发的全部 kwargs（其中包含发给其他 grid 的键），在那里警告只会刷屏。模拟器入口（`get_view_index` 等）的 kwargs 另行评估。

## 结果

- 新增 `tests/test_unknown_kwargs_warning.py`（6 个测试），覆盖：拼写错误时给出建议并指向调用方；不相近的名字没有建议，每个键只警告一次；已知键不警告；完整已知集合不警告；CityGML 入口在做任何工作之前先警告；防漂移检查。
- 核对了 README、示例 notebook、cli.py 和 scripts 中所有 get_voxcity 调用，没有会触发警告的键。
- CHANGELOG 的 Changed 下已添加条目。

## 遵循的最佳实践

尽早暴露错误（fail loudly / Python 的 `warnings` 协议，`stacklevel` 指向调用方）；先弃用式警告、再考虑收紧，保持向后兼容（deprecation-style rollout）；用测试防止登记表与源码漂移（single source of truth enforced by test）。
