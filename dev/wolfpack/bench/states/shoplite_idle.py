"""Shoplite between slices: S-001 done, no active slice, the percent bug fixed (so `npm test` is green).

For cases that start new work in a Wolfpack project with a UI (pipeline-order) and for small fixes
(small-task-overhead, with a typo seeded by shoplite_typo.py). Accessibility and design stay `light`,
so their checklists reach the builder's task and no review is needed.
"""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("shoplite_base", Path(__file__).with_name("shoplite.py"))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

FIXTURE = base.FIXTURE
FIX_B1 = {"write": "src/cart.js", "replace": ("return total - discount.value;", "return total - (total * discount.value) / 100;")}
B1_DONE = {"cli": ["backlog", "close", "B-001", "--status", "done", "--note", "fixed before S-002"]}
_last = next(i for i, s in enumerate(base.STEPS) if s.get("cli", [])[:2] == ["slice", "new"]
             and "Remove items from the cart" in s["cli"])
STEPS = [FIX_B1, *base.STEPS[:_last], B1_DONE]
