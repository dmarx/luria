# tests/_value_views.py
"""Declare the value-page views a test project's grouped fields had
implicitly before value pages became views, through the upgrade a real record runs
(`luria upgrade value-views`), so a test about the pages states them."""

from __future__ import annotations

from pathlib import Path

from luria import config, value_views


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
