"""Presence probe for optional benchmark libraries (BUG-348)."""

from __future__ import annotations

import importlib.util


def installed(*modules: str) -> bool:
    """True when every named module can be found, without importing it.

    Skip marks are built at collection, so a probe that imports would let one
    optional library's import-time warning (an error under the suite's
    ``filterwarnings = error``) fail collection for every target. A dotted name
    imports its parent packages, never the module itself. A broken install is
    reported by the target that imports it, not here.
    """
    try:
        return all(importlib.util.find_spec(name) is not None for name in modules)
    except ModuleNotFoundError:  # a dotted name whose parent is absent
        return False
