# luria/publications_upgrade.py
"""`luria upgrade publications`: move luria.yaml's `views:` into a file.

Writes `record/publications.d/default.yaml` holding every renderer and the
`views:` block as written, comments above it included, and puts
`publications:` where the block was. A text move rather than a YAML
round-trip, so the rest of luria.yaml keeps its comments and order.

Kept only if the record loads afterwards to the same rendered paths it had
before; otherwise both files are put back and the difference is named.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from . import writes
from .config import CONFIG_NAME, claims, load
from .publications import RENDERERS

TARGET = "record/publications.d/default.yaml"
KEY = "publications:\n- record/publications.d/*.yaml\n"
TOP = re.compile(r"^[A-Za-z_]")


def pending(root: Path) -> bool:
    text = (root / CONFIG_NAME).read_text(encoding="utf-8")
    return not re.search(r"^publications:", text, re.MULTILINE)


def split(text: str) -> tuple[str, str, str]:
    """(before, the views block with the comments heading it, after)."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines)
                  if re.match(r"^views:", line)), None)
    if start is None:
        return text, "", ""
    end = next((i for i in range(start + 1, len(lines))
                if TOP.match(lines[i])), len(lines))
    # Comments directly above a top-level key describe it: take them along.
    head = start
    while head > 0 and lines[head - 1].startswith("#"):
        head -= 1
    # Trailing comment lines belong to the next key, not to the views.
    while end > start + 1 and lines[end - 1].startswith("#"):
        end -= 1
    return ("".join(lines[:head]), "".join(lines[head:end]),
            "".join(lines[end:]))


def _paths(root: Path) -> set[str]:
    cfg = load(root)
    return {cfg.rel(p) for p, _, _ in claims(cfg)}


def run(root: Path, dry_run: bool = False) -> None:
    config_file = root / CONFIG_NAME
    if not pending(root):
        print("luria upgrade publications: luria.yaml already declares "
              "`publications:` — nothing to move")
        return
    text = config_file.read_text(encoding="utf-8")
    before, block, after = split(text)
    target = root / TARGET
    if target.exists():
        raise SystemExit(f"luria upgrade publications: {TARGET} exists; "
                         "move it aside or declare `publications:` by hand")
    publication = ("renders: [" + ", ".join(RENDERERS) + "]\n"
                   + (block or "views: {}\n"))
    config = before + KEY + after
    if dry_run:
        print(f"would write {TARGET}:\n{publication}\n"
              f"and replace luria.yaml's `views:` with:\n{KEY}")
        return
    was = _paths(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    writes.write_text(target, publication)
    writes.write_text(config_file, config)
    try:
        now = _paths(root)
    except Exception:
        writes.unlink(target)
        writes.write_text(config_file, text)
        raise
    if now != was:
        writes.unlink(target)
        writes.write_text(config_file, text)
        gained, lost = sorted(now - was), sorted(was - now)
        print("luria upgrade publications: the moved config renders other "
              f"paths (gained: {', '.join(gained) or 'none'}; lost: "
              f"{', '.join(lost) or 'none'}), so nothing was written",
              file=sys.stderr)
        raise SystemExit(1)
    print(f"luria upgrade publications: wrote {TARGET} "
          f"({'the views and ' if block else ''}every renderer) and "
          "declared `publications:` in luria.yaml; the same paths render")
