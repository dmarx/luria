#!/usr/bin/env python3
"""`luria concretize` — assign real numbers to temporary codes (ADR-049).

    luria concretize            # rename, rewrite, alias, regenerate
    luria concretize --check    # exit 1 naming any temporary code; no writes
    luria concretize --check --ref origin/main    # the same, asked of a ref

A merge-allocated scheme's documents arrive from their branches under
temporary codes (`ADR-tmp47fje`) precisely so that no branch claims a place in
the sequence. This command is the other half of that bargain, and it runs at
the serialization point — a merge queue, the job that lands PRs on the trunk
— because that is the only place "the next free number" is a fact rather
than a race.

For each scheme's temporary documents, oldest first by when they were
committed (the same ordering the changelog collector trusts, for the same
reason: a filename is not required to sort chronologically):

1. the next free number is assigned and the file renamed to the numeric
   shape (`ADR-123.md`);
2. every occurrence of the temporary code in current files is rewritten —
   which covers link labels and link targets in one pass, since the target
   is the code plus `.md`;
3. the temporary code is recorded in the document's `formerly:` frontmatter,
   which the resolver honours forever — a citation the rewrite cannot reach
   (a PR thread, an immutable commit message, another repository's
   `LU-`-prefixed reference, a branch cut before concretization) resolves to
   the concretized document instead of going dead (ADR-014's contract,
   extended through the rename).

The sweep is **full — history included** (ADR-040's second commitment, and
ADR-049 adopted it deliberately): a temporary code is temporary relative to
the record, so wherever the tree can be rewritten to the canonical ID, it
is — journals and the collected changelog too. After a run, exactly one
spelling of each code exists in the tree; the alias exists for the
citations that live *outside* it. Immutability of what was actually written
is git's guarantee, not the working tree's job.

`--check` is the trunk's guard. A temporary code on the default branch is
always wrong and mechanically fixable — run this command — so it fails
outright, which is ADR-035's bar for a check that may fail a build.

`--ref` asks it of a commit rather than the working tree, which is the
question to ask before cutting a branch (#325). The default branch's tip
carries temporary codes between a merge and the job that numbers them, and a
branch cut in that window conflicts on the renames. It reads the ref as last
fetched and fetches nothing. A ref it cannot read exits 2, so a script can
tell that from a code still waiting.
"""

# mention-ok-file: ADR-tmp47fje, ADR-123 — demonstration codes in the
# docstring above: ADR-049's worked example of the temporary shape, and the
# number it stands in for once concretized. Named for their spelling, not
# cited; ADR-123 has since been allocated, which is why this is mention-ok.

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from . import doc_refs
from . import new as new_mod
from .collect import _added_at
from .config import CONFIG_NAME, current
from . import writes


def pending() -> list[tuple[object, str, Path]]:
    """(scheme, tail, path) for every temporary document, in the order their
    numbers should be assigned: scheme by config order, then commit time."""
    out = []
    for scheme in current().schemes.values():
        temps = sorted(scheme.temp_documents().items(),
                       key=lambda item: _added_at(item[1]))
        out += [(scheme, tail, path) for tail, path in temps]
    return out


def pending_in(ref: str) -> list[tuple[object, str, Path]]:
    """`pending()` for the tree at `ref`, by scheme and code. Which schemes
    and where they live is the config checked out here, read once."""
    cfg = current()
    out = []
    for scheme in cfg.schemes.values():
        where = Path(cfg.rel(scheme.dir)).as_posix()
        listed = subprocess.run(
            ["git", "ls-tree", "-z", "--name-only", f"{ref}^{{commit}}",
             f"./{where}/"], cwd=cfg.root, capture_output=True, text=True)
        if listed.returncode:
            print(f"luria concretize: cannot read {ref}: "
                  f"{listed.stderr.strip()}", file=sys.stderr)
            raise SystemExit(2)
        for name in sorted(filter(None, listed.stdout.split("\0"))):
            path = cfg.root / name
            if (tail := scheme.temp_of(path)) is not None:
                out.append((scheme, tail, path))
    return out


def _record_alias(text: str, old_code: str) -> str:
    """`old_code` appended to the document's `formerly:` frontmatter — created
    after `status:` when the field doesn't exist yet, extended in place when
    it does. Runs after the tree-wide rewrite, so the alias is the only place
    the temporary code still appears."""
    if re.search(r"^formerly:", text, flags=re.MULTILINE):
        return re.sub(r"^(formerly:(?:\n- .*)*)", rf"\1\n- {old_code}", text,
                      count=1, flags=re.MULTILINE)
    return re.sub(r"^(status:.*)$", rf"\1\nformerly:\n- {old_code}", text,
                  count=1, flags=re.MULTILINE)


def rewritable_files() -> list[Path]:
    """Every file a code is rewritten in when its document is renamed:
    every file the record scans, history included, per ADR-040's second
    commitment (a spelling left behind in a journal is not preserved, it is a
    second name for the same document that grep and readers must both
    know), and `luria.yaml`, whose comments and blurbs cite decisions too.
    The files are every file any role names, with checks or without
    (ADR-182): a temporary code left in any of them would dangle once
    its document is numbered. Generated pages are in no role and are
    regenerated. One list, read by `concretize` and `unconcretize` alike,
    so the two directions of a rename reach the same files (DP-4)."""
    from . import bindings
    cfg = current()
    files = bindings.named_files()
    if (config_file := cfg.root / CONFIG_NAME).is_file():
        files.append(config_file)
    seen: set[Path] = set()
    return [p for p in files if not (p in seen or seen.add(p))]


def _rewrite_files(renames: list[tuple[str, str]]) -> int:
    """Every occurrence of each old code, in `rewritable_files`."""
    touched = 0
    for path in rewritable_files():
        text = new = path.read_text(encoding="utf-8")
        for old, target in renames:
            new = new.replace(old, target)
            # An anchor spells the code in lower case (`#adr-tmp47fje`,
            # `name="adr-tmp47fje"`), which a case-sensitive replace walks
            # straight past — leaving a live link pointing at a heading that
            # no longer exists. Generated views are re-derived and so were
            # never at risk; a hand-written or migration-written link is.
            if (low := old.lower()) != old:
                new = new.replace(low, target.lower())
        if new != text:
            writes.write_text(path, new)
            touched += 1
    return touched


def run(check: bool = False, ref: str = "") -> None:
    """Concretize every temporary code — or, with --check, exit 1 naming the
    ones that exist (the trunk guard: a temp code on main means this command
    didn't run where merges serialize). `--check --ref REF` asks it of a
    commit, as last fetched, and exits 2 if it cannot be read."""
    cfg = current()
    if ref and not check:
        raise SystemExit("luria concretize: --ref goes with --check — only "
                         "the working tree can be concretized")
    todo = pending_in(str(ref)) if ref else pending()
    where = f" in {ref}" if ref else ""
    if check:
        if todo:
            print(f"luria concretize: {len(todo)} temporary code(s) awaiting "
                  f"concretization{where}", file=sys.stderr)
            for scheme, tail, path in todo:
                print(f"  {scheme.prefix}-{tail}  {cfg.rel(path)}",
                      file=sys.stderr)
            raise SystemExit(1)
        print(f"luria concretize: no temporary codes{where}")
        return
    if not todo:
        print("luria concretize: nothing to do")
        return

    renames: list[tuple[str, str, Path, Path, int]] = []
    next_free = {s.prefix: max(s.documents(), default=0) + 1
                 for s, _, _ in todo}
    for scheme, tail, path in todo:
        number = next_free[scheme.prefix]
        next_free[scheme.prefix] = number + 1
        renames.append((f"{scheme.prefix}-{tail}", scheme.code(number),
                        path, scheme.dir / scheme.filename(number), number))

    _rewrite_files([(old, new) for old, new, _, _, _ in renames])
    for old, new, src, dest, number in renames:
        # The tree-wide pass already rewrote this document's own heading and
        # cross-references; what remains is its identity — written into the
        # document as `number:` and projected onto the filename (#219) — and the
        # alias that keeps the old name resolving forever.
        #
        # This is the moment a merge-allocated document acquires a number at
        # all: until now it had a temporary tail and no claim on the sequence
        # (ADR-049), which is exactly why `luria new` leaves `number:` out and
        # this command puts it in.
        text = _record_alias(src.read_text(encoding="utf-8"), old)
        writes.write_text(dest, new_mod.write_number(text, number))
        writes.unlink(src)
        print(f"{old} → {new}")

    # No view is rendered here. Concretizing rewrites the sources; the
    # pages over them are mantle's publication's to rewrite (ADR-171).


if __name__ == "__main__":
    import fire
    fire.Fire(run)
