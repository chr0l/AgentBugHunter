"""Compatibility entry point for :mod:`cbh.engine.attack_metrics`."""

import runpy
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

if __name__ == "__main__":
    runpy.run_module("cbh.engine.attack_metrics", run_name="__main__")
else:
    from cbh.engine import attack_metrics as _impl

    sys.modules[__name__] = _impl
