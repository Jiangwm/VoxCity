"""Warn about keyword arguments that a ``**kwargs`` entry point never reads.

Several public functions accept ``**kwargs`` and read options with
``kwargs.get(...)``; a misspelled key is otherwise dropped silently. See
ADR 0034 (generator) and ADR 0035 (visibility simulators).
"""
from __future__ import annotations

import difflib
import sys
import warnings
from typing import Iterable, Mapping


def _called_from_voxcity(depth: int) -> bool:
    try:
        frame = sys._getframe(depth + 1)
    except ValueError:
        return False
    name = frame.f_globals.get("__name__", "")
    return name == "voxcity" or name.startswith("voxcity.")


def warn_unknown_kwargs(
    func_name: str,
    kwargs: Mapping[str, object],
    known: Iterable[str],
    *,
    skip_internal_callers: bool = True,
) -> list[str]:
    """Emit one ``UserWarning`` per key in *kwargs* that is not in *known*.

    Never raises. The warning points at the caller of *func_name*
    (``stacklevel=3``). With *skip_internal_callers* (default) nothing is
    emitted when that caller is VoxCity itself: internal code forwards a
    wider option dict on purpose (e.g. diffuse irradiance -> SVF).

    Returns the unknown keys (sorted), whether or not a warning was shown.
    """
    known_set = frozenset(known)
    unknown = sorted(set(kwargs) - known_set)
    if not unknown:
        return unknown
    # frame 0: this helper, 1: the public function, 2: its caller
    if skip_internal_callers and _called_from_voxcity(2):
        return unknown
    candidates = sorted(known_set)
    for key in unknown:
        close = difflib.get_close_matches(key, candidates, n=1)
        hint = f" Did you mean {close[0]!r}?" if close else ""
        warnings.warn(
            f"{func_name}() got an unknown keyword argument {key!r}; "
            f"it is ignored.{hint}",
            UserWarning,
            stacklevel=3,
        )
    return unknown
