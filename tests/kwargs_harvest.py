"""Static harvest of the keyword arguments a ``**kwargs`` entry point reads.

Follows ``**kwargs`` forwarding across modules (resolving relative imports),
tracks aliases made with ``kwargs.copy()``, ``dict(kwargs)`` and
``{k: v for k, v in kwargs.items() ...}``, and reports uses it cannot see
through ("opaque"). Used by the unknown-kwargs drift tests (ADR 0043).
"""
from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
_MODULES: dict = {}


def _load(mod):
    if mod in _MODULES:
        return _MODULES[mod]
    parts = mod.split(".")
    path = SRC.joinpath(*parts).with_suffix(".py")
    if not path.exists():
        path = SRC.joinpath(*parts, "__init__.py")
    if not path.exists():
        _MODULES[mod] = None
        return None
    tree = ast.parse(path.read_text(encoding="utf-8"))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    pkg = mod if path.name == "__init__.py" else mod.rsplit(".", 1)[0]
    imports = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                base = pkg.split(".")
                base = base[: len(base) - (node.level - 1)]
                target = ".".join(base + ([node.module] if node.module else []))
            else:
                target = node.module or ""
            for alias in node.names:
                imports[alias.asname or alias.name] = (target, alias.name)
    _MODULES[mod] = (funcs, imports)
    return _MODULES[mod]


def _resolve(mod, name, depth=0):
    loaded = _load(mod)
    if loaded is None or depth > 5:
        return None
    funcs, imports = loaded
    if name in funcs:
        return mod, funcs[name]
    if name in imports:
        return _resolve(*imports[name], depth + 1)
    return None


def _analyse(fn, dict_param=None, use_kwarg=True):
    """Return (keys read, forwards, opaque uses).

    *forwards* holds ``(callee, None)`` for ``**kwargs`` forwarding and
    ``(callee, index)`` when the dict is passed as positional argument *index*.
    With *dict_param*, that plain parameter is analysed as the options dict.
    """
    names = set()
    if use_kwarg and fn.args.kwarg is not None:
        names.add(fn.args.kwarg.arg)
    if dict_param is not None:
        names.add(dict_param)
    if not names:
        return set(), [], []

    def is_alias_source(v):
        if isinstance(v, ast.Call):
            f = v.func
            if (isinstance(f, ast.Attribute) and f.attr == "copy" and not v.args
                    and isinstance(f.value, ast.Name) and f.value.id in names):
                return True
            if (isinstance(f, ast.Name) and f.id == "dict" and len(v.args) == 1
                    and not v.keywords and isinstance(v.args[0], ast.Name)
                    and v.args[0].id in names):
                return True
        if isinstance(v, ast.DictComp) and len(v.generators) == 1:
            it = v.generators[0].iter
            if (isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute)
                    and it.func.attr == "items" and isinstance(it.func.value, ast.Name)
                    and it.func.value.id in names):
                return True
        return False

    changed = True
    while changed:
        changed = False
        for node in ast.walk(fn):
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id not in names and is_alias_source(node.value)):
                names.add(node.targets[0].id)
                changed = True

    seen = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign) and is_alias_source(node.value):
            for sub in ast.walk(node.value):
                if isinstance(sub, ast.Name) and sub.id in names:
                    seen.add(id(sub))

    # for k in ("a", "b"): ... kwargs[k]  ->  loop variable stands for constants
    loop_consts = {}
    for node in ast.walk(fn):
        if (isinstance(node, ast.For) and isinstance(node.target, ast.Name)
                and isinstance(node.iter, (ast.Tuple, ast.List))
                and all(isinstance(e, ast.Constant) for e in node.iter.elts)):
            loop_consts[node.target.id] = {e.value for e in node.iter.elts}

    keys, forwards, opaque = set(), [], []
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            f = node.func
            if (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                    and f.value.id in names and id(f.value) not in seen):
                seen.add(id(f.value))
                if (f.attr in ("get", "pop", "setdefault") and node.args
                        and isinstance(node.args[0], ast.Constant)):
                    keys.add(node.args[0].value)
                elif f.attr == "update":
                    pass  # adds keys for a callee; reads nothing on its own
                else:
                    opaque.append(f"{f.value.id}.{f.attr}() line {node.lineno}")
            if isinstance(f, ast.Name) and f.id == "warn_unknown_kwargs":
                for sub in node.args:
                    if isinstance(sub, ast.Name) and sub.id in names:
                        seen.add(id(sub))
            callee = f.id if isinstance(f, ast.Name) else (
                f.attr if isinstance(f, ast.Attribute) else None)
            for kw in node.keywords:
                if kw.arg is None and isinstance(kw.value, ast.Name) and kw.value.id in names:
                    seen.add(id(kw.value))
                    if callee:
                        forwards.append((callee, None))
            if callee and callee != "warn_unknown_kwargs":
                for idx, arg in enumerate(node.args):
                    if isinstance(arg, ast.Name) and arg.id in names and id(arg) not in seen:
                        seen.add(id(arg))
                        forwards.append((callee, idx))
        elif (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                and node.value.id in names):
            seen.add(id(node.value))
            if isinstance(node.slice, ast.Constant):
                keys.add(node.slice.value)
            elif isinstance(node.slice, ast.Name) and node.slice.id in loop_consts:
                keys |= loop_consts[node.slice.id]
            else:
                opaque.append(f"{node.value.id}[expr] line {node.lineno}")
        elif (isinstance(node, ast.Compare) and len(node.comparators) == 1
                and isinstance(node.comparators[0], ast.Name)
                and node.comparators[0].id in names):
            seen.add(id(node.comparators[0]))
            if isinstance(node.left, ast.Constant):
                keys.add(node.left.value)
    for node in ast.walk(fn):
        if (isinstance(node, ast.Name) and node.id in names and id(node) not in seen
                and isinstance(node.ctx, ast.Load)):
            opaque.append(f"bare {node.id} line {node.lineno}")
    return keys, forwards, opaque


def harvest(module: str, func: str):
    """Keys readable through *module.func*'s ``**kwargs`` chain.

    Returns ``(keys, opaque, unresolved)``. A forwarded callee's named
    parameters count as readable, since ``**kwargs`` can bind them.
    """
    keys, opaque, unresolved, visited = set(), [], [], set()
    stack = [(module, func, True, None)]
    while stack:
        mod, name, top, index = stack.pop()
        found = _resolve(mod, name)
        if found is None:
            unresolved.append(f"{mod}:{name}")
            continue
        rmod, fn = found
        if (rmod, fn.name, index) in visited:
            continue
        visited.add((rmod, fn.name, index))
        if index is None:
            k, forwards, op = _analyse(fn)
        else:
            # the options dict was passed positionally: only that parameter
            # carries the caller's keys
            params = fn.args.posonlyargs + fn.args.args
            if index >= len(params):
                opaque.append(f"{rmod}.{fn.name}: positional dict index {index}")
                continue
            k, forwards, op = _analyse(fn, params[index].arg, use_kwarg=False)
        keys |= k
        if not top and index is None:
            keys |= {a.arg for a in fn.args.args + fn.args.kwonlyargs}
        opaque += [f"{rmod}.{fn.name}: {o}" for o in op]
        stack.extend((rmod, callee, False, idx) for callee, idx in forwards)
    return keys, opaque, unresolved
