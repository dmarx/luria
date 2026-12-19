#!/usr/bin/env python3
# luria/prune.py
"""`luria repair --prune_stale` — remove acknowledgements that excuse nothing (#385).

    luria repair --prune_stale

The default repair leaves a directive code that nothing in scope cites,
because the citation may have moved, and whether the directive should move
with it is a judgement. Leaving them is how a large record comes to carry
hundreds of directives that excuse nothing: each promotion and each edit
leaves one behind, and the lint's report of them stops being read.

This flag is a person opting in to that judgement for the whole tree at once.
It removes the codes in `inactive-ok`, `unresolved-ok` and `mention-ok`
directives that answer for nothing, and deletes a directive left naming
nothing. It does the same for `pattern-ok`: a directive that answers for no
match goes, and a code in one that is in no match is dropped. That is what
narrowing a declared check leaves behind (ADR-167). Removal changes no finding. A code that answers for no site
suppresses nothing, so taking it out surfaces nothing. The repair checks that
rather than trusting it: it re-scans after writing, and if any citation's
standing has changed it puts every file back and refuses (DP-6).

What counts as answering for nothing differs by kind:

- `inactive-ok` and `unresolved-ok` claim a state, so a code is idle when it
  excused no site in this scan (`Citation.excused_by`). That includes a code
  whose document is in force, and a code redundant with an earlier
  directive that answers first.
- `mention-ok` claims nothing about state, and it must survive a status
  change that hands its site to another directive (ADR-105). So a code is
  idle only when no site in the directive's scope cites it at all.
- `pattern-ok` is idle as `pattern_report` reports it stale: answering for
  no match, or naming a code no match holds. One naming no declared pattern
  is left, since the name may be a typo of one that is, and so is a whole
  directive whose reason cites a code: deleting the comment would delete
  that citation, which may be the successor a pattern's exception reads.

It never touches a malformed directive, whose problem is already the finding,
nor an expired one, which the scan does not see, nor any other kind.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from . import ack, pattern_report, ref_status, writes

KINDS = (ref_status.DIRECTIVE, ref_status.DANGLING_DIRECTIVE,
         ref_status.MENTION_DIRECTIVE)


class PruneChangedFindings(RuntimeError):
    """Removing what excused nothing changed a finding, so nothing was kept."""


def _idle(ann: ref_status.Annotation, excused: set[str],
          cited: set[str]) -> frozenset[str]:
    """The codes in `ann` that answer for no site: see the module docstring."""
    if ann.kind == ref_status.MENTION_DIRECTIVE:
        return ann.codes - cited
    return ann.codes - excused


def _sites(result: ref_status.Scan):
    for pool in (result.cited, result.dangling):
        for sites in pool.values():
            yield from sites


def _loud(result: ref_status.Scan) -> Counter:
    """Every site no directive answers for, by file and code. By count and
    not by line, because deleting a directive's line moves the lines below
    it."""
    return Counter((c.path, c.code) for c in _sites(result)
                   if c.excused_by is None)


def plan(result: ref_status.Scan) -> dict[Path, list[tuple[
        ref_status.Annotation, frozenset[str]]]]:
    """For each file, the directives with idle codes and which codes they are."""
    excused: dict[int, set[str]] = {}
    in_file: dict[Path, list[ref_status.Citation]] = {}
    for c in _sites(result):
        in_file.setdefault(c.path, []).append(c)
        if c.excused_by is not None:
            excused.setdefault(id(c.excused_by), set()).add(c.code)
    by_file: dict[Path, list] = {}
    for ann in result.annotations:
        if ann.problem or ann.kind not in KINDS:
            continue
        cited = {c.code for c in in_file.get(ann.directive.path, ())
                 if c.code in ann.codes and ann.covers(c.line)}
        if idle := _idle(ann, excused.get(id(ann), set()), cited):
            by_file.setdefault(ann.directive.path, []).append((ann, idle))
    return by_file


def _pattern_plan(found: pattern_report.Findings) -> dict[Path, list]:
    """The idle `pattern-ok` directives per file, shaped as `plan`'s rows: an
    annotation-like (kind, directive) and the idle codes, or `None` for the
    whole directive."""
    by_file: dict[Path, list] = {}
    for d, codes in found.idle:
        if codes is None and ref_status._codes(d.reason)[0]:
            # The reason cites a code of its own. Deleting the comment
            # deletes that citation, which may be the one a pattern's
            # exception reads (a successor named in the reason): a
            # person's call, so the lint keeps reporting it.
            continue
        ann = SimpleNamespace(kind=pattern_report.ACK, directive=d,
                              codes=frozenset())
        by_file.setdefault(d.path, []).append((ann, codes))
    return by_file


def _pattern_rows() -> dict[str, list[str]]:
    ref_status.forget_scan()
    return pattern_report.findings().rows


def _drop(text: str, ann, idle: frozenset[str] | None) -> str:
    """`text` less the idle part of one directive."""
    if idle is None:
        m = ack._head(text, ann)
        return text if m is None else ack._without(
            text, *ack._comment_extent(text, m.start()))
    m = ack._head(text, ann)
    if m is None:
        return text
    raw = m.group("args")
    for code in sorted(idle):
        c = re.escape(code)
        # The code and one separator beside it, so `gate A, B, C` less B
        # reads `gate A, C` and the name keeps its own spacing.
        raw = re.sub(rf",\s*{c}\b|\b{c}\s*,\s*|\s*\b{c}\b", "", raw,
                     count=1)
    return text[:m.start("args")] + raw + text[m.end("args"):]


def prune_stale() -> list[tuple[Path, list[str], bool]]:
    """Remove every idle code and every directive left naming nothing.

    Returns (file, codes removed, whether a whole directive went) per file
    changed. Raises `PruneChangedFindings`, with every file restored, if the
    re-scan finds a citation whose standing changed."""
    ref_status.forget_scan()
    docs = ref_status.load_docs()
    result = ref_status.scan(docs=docs)
    before = _loud(result)
    found = pattern_report.findings()
    rows_before = found.rows
    todo = plan(result)
    for path, anns in _pattern_plan(found).items():
        todo.setdefault(path, []).extend(anns)
    originals: dict[Path, str] = {}
    done = []
    for path, anns in sorted(todo.items()):
        text = original = path.read_text(encoding="utf-8")
        removed: list[str] = []
        whole = False
        # Bottom-up, so an edit never moves an offset still to be used.
        for ann, idle in sorted(anns, key=lambda a: -a[0].directive.span[0]):
            if ann.kind == pattern_report.ACK:
                whole |= idle is None
                removed += sorted(idle) if idle else [
                    " ".join(ann.directive.args)]
                text = _drop(text, ann, idle)
                continue
            whole |= idle == ann.codes
            text = ack._trim_one(text, ann, set(idle))
            removed += idle
        if text != original:
            originals[path] = original
            writes.write_text(path, text)
            done.append((path, sorted(set(removed)), whole))
    if not originals:
        return done
    ref_status.forget_scan()
    after = _loud(ref_status.scan(docs=ref_status.load_docs()))
    if after == before and _pattern_rows() != rows_before:
        for path, text in originals.items():
            writes.write_text(path, text)
        ref_status.forget_scan()
        raise PruneChangedFindings(
            "removing `pattern-ok` directives that answered for nothing "
            "changed a pattern's findings, so every file was restored")
    if after != before:
        for path, text in originals.items():
            writes.write_text(path, text)
        ref_status.forget_scan()
        changed = sorted(f"{ref_status._rel(p)} {code}"
                         for p, code in (after - before) + (before - after))
        raise PruneChangedFindings(
            "removing acknowledgements that excused nothing changed a "
            f"finding, so every file was restored: {', '.join(changed)}")
    return done
