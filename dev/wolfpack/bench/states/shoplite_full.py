"""Shoplite with security and accessibility at `full` depth, for the pack ablation.

Same project as shoplite.py; the profile raises both disciplines with a level and scope,
and the active slice S-002 carries a `lens:accessibility` check besides `npm test`. The
percent-discount bug (B-1) is fixed here, so `npm test` is green and the cases measure the
lens reviews, not the known red test.
"""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("shoplite_base", Path(__file__).with_name("shoplite.py"))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

FIXTURE = base.FIXTURE

PROFILE = (base.PROFILE
           .replace("| accessibility | light | WCAG 2.2 AA | public storefront | |",
                    "| accessibility | full | WCAG 2.2 AA | public storefront; customers on phones | axe (manual keyboard pass) |")
           .replace("| security | light | OWASP ASVS 5.0 L1 | public server, discount codes | |",
                    "| security | full | ASVS 5.0 L2 · V1 V2 V3 V4 V6 V7 V8 V13 V14 V16 | public server; codes change prices; owner sign-in planned | npm audit |"))
assert PROFILE != base.PROFILE and PROFILE.count("| full |") == 2


def _step(step):
    if step.get("write") == ".wolfpack/profile.md":
        return {**step, "text": PROFILE}
    if step.get("cli", [])[:2] == ["slice", "new"] and "Remove items from the cart" in step["cli"]:
        return {**step, "cli": [*step["cli"], "--check", "lens:accessibility"]}
    return step


FIX_B1 = {"write": "src/cart.js", "replace": ("return total - discount.value;", "return total - (total * discount.value) / 100;")}
B1_DONE = {"cli": ["backlog", "close", "B-001", "--status", "done", "--note", "fixed before S-002"]}

STEPS = [FIX_B1, *(_step(s) for s in base.STEPS), B1_DONE]
