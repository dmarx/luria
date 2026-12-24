# luria/stamps.py
"""A page stamped as `luria index`'s that luria no longer writes (ADR-171).

luria 3.0 writes only its own views: a `render: document` page, the status
reports, the record description and the configuration reference. A page it
wrote before — a scheme's index, a value page, a chain or pattern page, a
journal's books — stays on disk with its stamp, reading as generated and
current, until mantle's publication writes it or someone deletes it. Left
alone it reads exactly like a page that is still kept (DP-15), so the lint
names it, with the upgrade that binds it in views.yaml.

A violation, not a report: it is always wrong, and the upgrade fixes it.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from .config import claims, current

# What every page luria writes opens a line with. A page that only mentions
# the stamp in prose does not start a line with it.
STAMP_RE = re.compile(r"^<!-- GENERATED\b.*\bby `luria index`", re.MULTILINE)


def _markdown(root: Path) -> list[Path]:
    """The repository's markdown: git's tracked and untracked-unignored
    files where there is a repository, else every file outside a hidden
    directory."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "-co", "--exclude-standard", "--", "*.md"],
            cwd=root, capture_output=True, text=True)
    except OSError:
        out = None
    if out is not None and out.returncode == 0:
        return [root / line for line in out.stdout.splitlines() if line]
    return [p for p in sorted(root.rglob("*.md"))
            if not any(part.startswith(".") for part in p.relative_to(root).parts)]


def _records() -> list[tuple[Path, set[Path], object]]:
    """(root, what luria writes there, its config) for this record and each
    record it nests (ADR-078), deepest first: a nested record's pages are
    its own config's to account for, published by its own views.yaml."""
    from .config import rooted
    cfg = current()
    out = []
    for record in cfg.nested_records():
        with rooted(record):
            child = current()
            out.append((child.root, {Path(os.path.normpath(p))
                                     for p, _, _ in claims(child)}, child))
    out.append((cfg.root, {Path(os.path.normpath(p)) for p, _, _ in claims(cfg)}, cfg))
    return out


def check(errors: list[str]) -> None:
    cfg = current()
    records = _records()
    for path in _markdown(cfg.root):
        path = Path(os.path.normpath(path))
        root, ours, owner = next(r for r in records
                                 if r[0] == path or r[0] in path.parents)
        if path in ours or owner.publishes(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if STAMP_RE.search(text):
            errors.append(
                f"{cfg.rel(path)}: stamped as written by `luria index`, which "
                f"no longer writes it (ADR-171) — `luria upgrade publication` "
                f"binds it in views.yaml for mantle to write, or delete it")
