#!/usr/bin/env python3
"""Ops scripts must resolve their root from STRATFORGE_STATE, not a legacy name.

These scripts historically read `NAUTILUS_ROOT`, later also `PRO_TRADER_ROOT`.
Neither is set by any unit, wrapper, or cron, so the env branch was dead and
every script silently fell back to its own tree. `STRATFORGE_STATE` is the name
the package (`stratforge.state.state_root`) and all three unit files already use
for "the directory holding config/ and data/".

The behaviour contract asserted here: with STRATFORGE_STATE set, each script's
module-level ROOT is that directory; without it, the script's own tree.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SCRIPTS = (
    "backup_journals",
    "daily_sre_deliver",
    "daily_sre_snapshot",
    "ops_watchdog",
    "paper_status",
    "paper_status_donch",
    "trade_alert_poll",
)

LEGACY_ENV_NAMES = ("NAUTILUS_ROOT", "PRO_TRADER_ROOT")


def _load(name: str):
    sys.modules.pop(f"scripts.{name}", None)
    return importlib.import_module(f"scripts.{name}")


def test_scripts_honor_stratforge_state(tmp_path, monkeypatch):
    for legacy in LEGACY_ENV_NAMES:
        monkeypatch.delenv(legacy, raising=False)
    monkeypatch.setenv("STRATFORGE_STATE", str(tmp_path))
    for name in SCRIPTS:
        mod = _load(name)
        assert Path(mod.ROOT) == tmp_path, f"{name}.ROOT={mod.ROOT} ignored STRATFORGE_STATE"


def test_scripts_fall_back_to_their_own_tree(monkeypatch):
    for legacy in LEGACY_ENV_NAMES + ("STRATFORGE_STATE",):
        monkeypatch.delenv(legacy, raising=False)
    for name in SCRIPTS:
        mod = _load(name)
        assert Path(mod.ROOT) == ROOT, f"{name}.ROOT={mod.ROOT} should default to the tree"


def test_no_legacy_root_env_names_in_source():
    for name in SCRIPTS:
        src = (ROOT / "scripts" / f"{name}.py").read_text()
        for legacy in LEGACY_ENV_NAMES:
            assert legacy not in src, f"scripts/{name}.py still references {legacy}"


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        import os

        os.environ.pop("NAUTILUS_ROOT", None)
        os.environ.pop("PRO_TRADER_ROOT", None)
        os.environ["STRATFORGE_STATE"] = td
        for n in SCRIPTS:
            m = _load(n)
            assert str(m.ROOT) == td, (n, m.ROOT)
    print("ALL STATE-ROOT TESTS PASS")
