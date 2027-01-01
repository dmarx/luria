# luria/publication_upgrade.py
"""`luria upgrade publication` — move the pages luria wrote to mantle's
publication (ADR-171, removed at parity).

For each key that asked luria for a page (`rendering_keys.moves`), it
writes the views.yaml `files:` binding that writes the page now and deletes
the key from luria.yaml. Two kinds of page no key names, and it finds them
by the stamp `luria index` left on the committed file:

- a scheme's index beside its sources, which was the default;
- a journal's books, which `journals.<name>.output` placed.

The status reports luria wrote until 3.0 have nothing to bind: their
config key (`paths.reports`) goes, and so do the reports themselves, found
by name and stamp where the key put them or, with no key, at the default
`docs/reports/`. A report views.yaml binds is mantle's to overwrite and is
kept.

A binding already in views.yaml for the same output is kept as it is, so a
second run writes nothing. A page it cannot move (a view over a template of
the record's own) it names, and leaves its key for a person to move by hand.

Nothing here goes through `config.load()`: the config this repairs is the
one the loader refuses.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

from . import writes, yaml_edit
from .rendering_keys import Moved, bound, moves
from .stamps import STAMP_RE

PUBLICATION = "views.yaml"
STAMP = "by `luria index`"


def _stamped(path: Path) -> bool:
    try:
        return STAMP in path.read_text(encoding="utf-8")
    except OSError:
        return False


# The reports `luria index` wrote until 3.0, and where they went by default.
REPORTS = ("reference-status.md", "pending-decisions.md", "unbound-lineage.md")
REPORTS_DIR = "docs/reports"


def stale_reports(root: Path) -> list[Path]:
    """luria's own 2.x status reports still on disk and bound by nothing."""
    parsed = yaml.safe_load((root / "luria.yaml").read_text(encoding="utf-8")) or {}
    parsed = parsed.get("luria", parsed)
    paths = parsed.get("paths") if isinstance(parsed.get("paths"), dict) else {}
    where = root / str(paths.get("reports") or REPORTS_DIR)
    publication = root / PUBLICATION
    views = (yaml.safe_load(publication.read_text(encoding="utf-8")) or {}) \
        if publication.exists() else {}
    bound = {str((b or {}).get("output") or "") for b in (views.get("files") or {}).values()}
    out = []
    for name in REPORTS:
        path = where / name
        if path.relative_to(root).as_posix() in bound:
            continue
        try:
            if STAMP_RE.search(path.read_text(encoding="utf-8")):
                out.append(path)
        except OSError:
            pass
    return out


def _unkeyed(root: Path, parsed: dict) -> list[Moved]:
    """The pages luria wrote that no key asked for, found by their stamp."""
    out = []
    for prefix, spec in (parsed.get("schemes") or {}).items():
        spec = spec if isinstance(spec, dict) else {}
        if "render" in spec or "output" in spec or not spec.get("dir"):
            continue
        index = f"{str(spec['dir']).rstrip('/')}/README.md"
        if _stamped(root / index):
            out.append(Moved(f"schemes.{str(prefix).upper()}", f"{str(prefix).lower()}-index",
                             {"layout": "scheme-index", "scheme": str(prefix).upper(),
                              "output": index}))
    for name, spec in (parsed.get("journals") or {}).items():
        output = str((spec or {}).get("output") or "").rstrip("/")
        if output and _stamped(root / output / "README.md"):
            out.append(Moved(f"journals.{name}", f"{name}-books",
                             {"layout": "journal-book", "journal": str(name), "output": output}))
    # The record description, and in luria's own tree its configuration
    # reference: luria wrote both under `paths.docs` with no key asking
    # (ADR-180). An adopting project's stamped reference is the pre-ADR-059
    # copy `repair` retires, not a page to keep writing.
    paths = parsed.get("paths") if isinstance(parsed.get("paths"), dict) else {}
    docs = str(paths.get("docs") or "docs").rstrip("/")
    pages = [("record.md", "record", "record-description")]
    if (root / "luria" / "config.py").is_file():
        pages.append(("configuration.md", "configuration", "configuration-reference"))
    for file, name, layout in pages:
        if _stamped(root / docs / file):
            out.append(Moved("paths.docs", name, {"layout": layout, "output": f"{docs}/{file}"}))
    return out


def _delete(doc, where: str) -> None:
    """Delete `schemes.P.render`, `chains.N.output`, `views.N` or
    `paths.reports` from the round-trip document; a `views:` or `paths:`
    left empty goes too."""
    *path, key = where.split(".")
    parent = yaml_edit.at(doc, tuple(path)) if path else doc
    if parent is not None and key in parent:
        yaml_edit.delete(parent, key)
    if path in (["views"], ["paths"]) and not doc.get(path[0]):
        yaml_edit.delete(doc, path[0])


def plan(root: Path) -> tuple[str, str, list[Moved], list[Moved]]:
    """(new luria.yaml, new views.yaml, what moved, what it could not)."""
    config_text = (root / "luria.yaml").read_text(encoding="utf-8")
    parsed = yaml.safe_load(config_text) or {}
    wrapped = "luria" in parsed
    parsed = parsed.get("luria", parsed)
    found = moves(parsed, bound(root))
    # A scheme whose index was explicit has dropped out of `_unkeyed`
    # already; one that was the default index beside its sources is there.
    found += _unkeyed(root, parsed)
    publication = root / PUBLICATION
    views_text = publication.read_text(encoding="utf-8") if publication.exists() else ""
    views = yaml_edit.load(views_text) if views_text.strip() else yaml_edit.load("files: {}\n")
    files = yaml_edit.ensure(views, ("files",))
    taken = {str((b or {}).get("output") or ""): n for n, b in files.items()}
    moved, by_hand = [], []
    config = yaml_edit.load(config_text)
    body = config["luria"] if wrapped else config
    for m in found:
        if m.binding is None:
            by_hand.append(m)
            # The site's title is the one `site` key mantle's site has a
            # place for; the rest (branding, exclusions) it has none for.
            title = (parsed.get("site") or {}).get("title") if m.where == "site" else None
            if title and "title" not in views:
                views["title"] = str(title)
            if m.drop:
                _delete(body, m.where)
            continue
        # The keys that asked for the page go; a page found by its stamp
        # (`schemes.P`, `journals.N`, `paths.docs`) was asked for by no key, a
        # kept key stays, and a scheme's `output` is dropped below with every
        # other one.
        deletes = not m.keep and (m.where.endswith(".render")
                                  or m.where.startswith(("chains.", "patterns.", "views.")))
        if m.binding["output"] in taken:
            # Already bound: a move only if a key still has to go, so a page
            # bound by an earlier run is not reported as moving again.
            if not deletes:
                continue
        else:
            name = m.name if m.name not in files else f"{m.name}-page"
            files[name] = m.binding
            taken[m.binding["output"]] = name
        moved.append(m)
        if deletes:
            _delete(body, m.where)
    # A non-document scheme's `output` named where its index rendered, and
    # nothing else; with the index bound, the key means nothing.
    for prefix, spec in (body.get("schemes") or {}).items():
        if spec is not None and spec.get("render") != "document" and "output" in spec:
            yaml_edit.delete(spec, "output")
    return yaml_edit.dump(config), yaml_edit.dump(views), moved, by_hand


def bind(root: Path, name: str, binding: dict) -> str:
    """Add `binding` to views.yaml under `name`, keeping every comment;
    a binding already writing the same output is kept, and its name
    returned."""
    publication = root / PUBLICATION
    text = publication.read_text(encoding="utf-8") if publication.exists() else ""
    views = yaml_edit.load(text) if text.strip() else yaml_edit.load("files: {}\n")
    files = yaml_edit.ensure(views, ("files",))
    for n, b in files.items():
        if str((b or {}).get("output") or "") == binding["output"]:
            return str(n)
    name = name if name not in files else f"{name}-page"
    files[name] = binding
    writes.write_text(publication, yaml_edit.dump(views))
    return name


def _unchanged(root: Path, config_text: str, views_text: str) -> bool:
    """Whether the plan writes what is already there: every page bound, and
    no key left asking for one — a second run."""
    publication = root / PUBLICATION
    return (config_text == (root / "luria.yaml").read_text(encoding="utf-8")
            and publication.exists()
            and views_text == publication.read_text(encoding="utf-8"))


def run(root: Path, dry_run: bool = False) -> None:
    # Read before the config is rewritten: `paths.reports` says where they are.
    reports = stale_reports(root)
    config_text, views_text, moved, by_hand = plan(root)
    unchanged = _unchanged(root, config_text, views_text)
    if unchanged:
        moved = []
    for m in moved:
        b = m.binding
        print(f"  {m.where} → views.yaml files: {b['layout']} at {b['output']}")
    for m in by_hand:
        print(f"  {m.where}: not moved — {m.note}", file=sys.stderr)
    for path in reports:
        print(f"  {path.relative_to(root).as_posix()}: a status report luria no "
              f"longer writes — deleted")
    if not moved and not by_hand and not reports:
        print("luria upgrade publication: nothing to move — luria.yaml asks luria for no page")
        return
    if dry_run:
        print(f"(dry run: {len(moved)} page(s) would move, {len(reports)} report(s) "
              f"would be deleted; nothing written)")
        return
    if not unchanged:
        writes.write_text(root / "luria.yaml", config_text)
        writes.write_text(root / PUBLICATION, views_text)
    for path in reports:
        writes.unlink(path)
    print(f"luria upgrade publication: {len(moved)} page(s) bound in views.yaml"
          + (f"; {len(by_hand)} to move by hand (above)" if by_hand else "")
          + (f"; {len(reports)} stale report(s) deleted" if reports else "")
          + ". mantle writes them now: run `mantle publish` (or its action) to write them.")


def pending(root: Path) -> bool:
    """Whether this record still asks luria for a page, by key or by stamp."""
    try:
        config_text, views_text, _, by_hand = plan(root)
        return (bool(by_hand) or bool(stale_reports(root))
                or not _unchanged(root, config_text, views_text))
    except (OSError, yaml.YAMLError):
        return False
