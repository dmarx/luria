# tests/_value_views.py
"""Declare the value-page views a test project's grouped fields had
implicitly before value pages became views (ADR-147), so a test about the
pages states them. The planner is the one `luria upgrade value-views` ran
until 3.0, kept here for the fixtures."""

from __future__ import annotations

from pathlib import Path

from luria import config

import _value_views_plan as value_views


def with_value_views(root: Path) -> Path:
    found = value_views.plan(Path(root))
    (Path(root) / config.CONFIG_NAME).write_text(found.text)
    config.reset()
    return Path(root)


def value_pages(root: Path, prefix: str) -> dict[Path, str]:
    """Every value page the views render for scheme PREFIX."""
    from luria import adr_index
    cfg = config.current()
    dirs = {v.output.parent for v in cfg.views.values()
            if v.field and v.field[0] == prefix}
    return {p: t for p, t in adr_index.outputs().items() if p.parent in dirs}
