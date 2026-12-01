"""Compatibility entry point for the current, evidence-driven CSV reconciliation.

Defaults to an audit. Pass --apply only during the authorized evidence update.
Historical 2026-11-26 reports remain in the validation workspace.
"""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
runpy.run_path(str(Path(__file__).with_name("completion_evidence.py")), run_name="__main__")