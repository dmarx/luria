# luria/docs_scan.py
"""`luria upgrade docs-scan` — the hand-written pages luria stopped reading.

luria no longer scans `paths.docs` (ADR-180): everything there should be a
page luria or mantle writes. A page neither stamped is one a record still
keeps by hand, and from this release no reference check, citation count or
link fix reads it. This names each one, so the drop is announced rather
than silent (DP-015). It writes nothing: the fix is to file the page in
the record (a DOC, ADR-177, or a passage mantle composes), or to name it
in a role's `paths:` with the checks it needs, and both need judgement. A page views.yaml binds is
mantle's and is never listed, stamped or not.

Like every upgrade, it reads luria.yaml without `config.load()`.
"""

from __future__ import annotations

import fnmatch
from collections.abc import Callable
from pathlib import Path

import yaml

from .config import CONFIG_NAME, PLACEHOLDER
from .init import PUBLICATION
from .stamps import MANTLE_RE, STAMP_RE


def docs_dir(root: Path) -> Path:
    """`paths.docs`, read straight from luria.yaml; `docs` when unset."""
    path = root / CONFIG_NAME
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None
    paths = (raw or {}).get("paths") or {}
    return root / str(paths.get("docs") or "docs")


def bound(root: Path) -> Callable[[Path], bool]:
    """Whether views.yaml binds a path: a file, a page of a `{term}`
    binding, or anything under a directory binding (a journal's books).
    A bound page is mantle's whatever its bytes say, stamped or not."""
    path = root / PUBLICATION
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None
    outputs = [str(b["output"]) for b in ((raw or {}).get("files") or {}).values()
               if isinstance(b, dict) and b.get("output")]

    def test(page: Path) -> bool:
        rel = page.relative_to(root).as_posix()
        return any(fnmatch.fnmatchcase(rel, out.replace(PLACEHOLDER, "*"))
                   or (not out.endswith(".md") and rel.startswith(out.rstrip("/") + "/"))
                   for out in outputs)
    return test


def unread(root: Path) -> list[Path]:
    """Every markdown file under `paths.docs` that views.yaml does not bind
    and no writer stamped."""
    docs = docs_dir(root)
    if not docs.is_dir():
        return []
    is_bound = bound(root)
    out = []
    for path in sorted(docs.rglob("*.md")):
        if is_bound(path):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if not (STAMP_RE.search(text) or MANTLE_RE.search(text)):
            out.append(path)
    return out


def pending(root: Path) -> bool:
    return bool(unread(root))


def run(root: Path, dry_run: bool = False) -> None:
    """List the pages; there is nothing to write, so `dry_run` changes nothing."""
    pages = unread(root)
    if not pages:
        print(f"luria upgrade docs-scan: every page under "
              f"{docs_dir(root).relative_to(root).as_posix()}/ is one luria "
              f"or mantle writes; nothing goes unread.")
        return
    print(f"luria upgrade docs-scan: luria no longer reads these "
          f"{len(pages)} hand-written page(s) (ADR-180). File each in the "
          f"record, as a DOC (ADR-177) or a passage mantle composes, or name "
          f"it in a role's `paths:` (ADR-tmpuydai):\n")
    for path in pages:
        print(f"  {path.relative_to(root).as_posix()}")
