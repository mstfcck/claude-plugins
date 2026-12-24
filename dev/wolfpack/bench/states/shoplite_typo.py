"""Shoplite between slices with a one-word typo on the page: the smallest possible change."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("shoplite_idle", Path(__file__).with_name("shoplite_idle.py"))
idle = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(idle)

FIXTURE = idle.FIXTURE
STEPS = [{"write": "public/index.html", "replace": ("Codes are case sensitive.", "Codes are case sensitve.")},
         *idle.STEPS]
