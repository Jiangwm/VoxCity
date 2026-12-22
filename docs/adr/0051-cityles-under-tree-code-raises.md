# 0051 CityLES 的 under_tree_cityles_code 非法时不再静默回退

- 状态：已采纳
- 日期：2026-12-22
- 里程碑：V51

## 背景与问题

`export_landuse` / `export_cityles` 的文档写明：`under_tree_cityles_code` 一旦给出，就优先于 `under_tree_class_name`，作为树冠下地面的 CityLES 土地利用代码。

`_resolve_under_tree_code` 用 `int(...)` 转换该值，失败时 `except Exception: pass`，然后改走类名映射。传入 `'not_a_number'` 会得到 Bareland 的代码 9；传入 `3.7` 会被截成 3。调用方以为覆盖生效了，导出的 `landuse.txt` 却是另一套代码。

现有测试 `test_invalid_explicit_code` 只断言返回值是 int，把这个回退当成了预期行为。

## 决策

- 显式代码必须是整数，或能精确表示整数的字符串 / 整值浮点（例如 `'3'`、`3.0`）。
- 无法转换、非整数浮点、布尔值一律抛出 `ValueError`，不再回退到类名映射。
- 更新原先接受吞掉异常的测试，并补上数字字符串与非整数浮点用例。
- `None` 仍表示未提供，继续走类名映射。已有用例允许的整数代码（含 42）保持可用，本次不新增代码取值范围检查。

## 后果

- 写错的覆盖代码会立刻失败，而不是悄悄导出另一类土地利用。
- 合法整数覆盖、以及未提供覆盖时的类名映射，行为不变。
