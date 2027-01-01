# luria/pattern_report.py
"""Patterns declared `report: true`, as warning classes of their own.

    patterns:
      inverted_premise:
        match: "(c:CLAIM {status: 'Active'})-[:rests_on]->(p:CLAIM {status: 'Proposed'})"
        report: true
        blurb: An Active claim resting on a Proposed one.

A reference field checks that its target exists and is in force, and "in
force" counts `Proposed`. So an Active claim resting on a Proposed one, or an
Open question with an Active answer, was no finding at all — a blind spot no
release of luria could close for every record, because which shapes are wrong
is the record's own statement. A pattern is already how a record states a
shape (#371); `report: true` makes the shape a finding.

**One matcher.** The rows are `pattern_node/4` from the same lowering every
chain and view reads (`pattern_rules.py`), solved once for every reported
pattern — there is no second implementation of what a pattern means.

**One class per pattern, named after it.** So `lint.fail_on`, `lint.mute` and
`lint.baseline` name it the way they name `broken-chains`, and a pattern that
would shadow a built-in class is refused at load (`config._patterns`).

**A row is the first node's.** Each match is reported at the document its
first node lands on — the end the pattern is written from, which is where
the person who would fix it is looking — or at the file, when the first
node is a role's (`roles:`). That document or file acknowledges its rows:

    <!-- pattern-ok: inverted_premise — resting on the draft is deliberate -->

Any scope; it answers for every match of that pattern whose first node is
the document, because a pattern names no single site the way a citation
does. Naming codes narrows it to the matches that hold one of them,

    <!-- pattern-ok: retired_in_brief ADR-012 — the history this brief tells -->

so the next retired document the brief cites is still a finding, as with
`inactive-ok: ADR-012`; a code that is in no match is reported stale. Like every acknowledgement it is counted, and one that answers for no
row — the pattern stopped matching, or names no reported pattern — is
reported under `stale-directives`, so it cannot rot.

**Dated acknowledgements.** A pattern declared `acknowledgement: dated`
takes only a `pattern-ok` with `until <date>`: an undated one answers for
none of its matches, and is reported stale saying to give it a date — not
pruned, since the date is a person's to choose.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import directives, pattern_rules, ref_status
from .config import current

ACK = ref_status.PATTERN_DIRECTIVE


@dataclass
class Findings:
    # pattern name → unacknowledged rows, for each reported pattern that has any
    rows: dict[str, list[str]] = field(default_factory=dict)
    acknowledged: int = 0
    stale: list[str] = field(default_factory=list)
    # The well-formed `pattern-ok` directives that answer for nothing, and
    # which of their codes: `None` for the whole directive. What
    # `luria repair --prune_stale` removes; a malformed one, or one naming
    # no pattern (a typo of one, perhaps), is a person's call.
    idle: list[tuple[directives.Directive, frozenset[str] | None]] = field(
        default_factory=list)


def _acks(paths: set[Path]) -> dict[Path, list[directives.Directive]]:
    out: dict[Path, list[directives.Directive]] = {}
    for path in sorted(paths):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):        # pragma: no cover
            continue
        # Most documents carry none; the substring test spares them the
        # comment parse.
        if ACK in text and (found := directives.find(path, text, {ACK})):
            out[path] = found
    return out


def _parts(d: directives.Directive) -> tuple[set[str], set[str]]:
    """The pattern names a `pattern-ok` answers for, and the codes it
    narrows them to — read as `inactive-ok` reads its codes, so the two
    directives agree on what a code is (DP-004)."""
    codes, rest = ref_status._codes(" ".join(d.args))
    return set(ref_status.CODE_RE.sub(" ", rest).replace(",", " ").split()), codes


def _row(path: Path, nodes: tuple[str, ...], file: bool = False) -> str:
    """`where: FIRST — with the rest`, or for a match standing on a file,
    which has no code to name, `where: the rest`."""
    first, rest = nodes[0], list(dict.fromkeys(n for n in nodes[1:]
                                               if n != nodes[0]))
    where = current().rel(path)
    if file:
        return f"{where}: {', '.join(rest) or first}"
    tail = f" — with {', '.join(rest)}" if rest else ""
    return f"{where}: {first}{tail}"


def findings() -> Findings:
    """Every reported pattern's unacknowledged rows, the count acknowledged,
    and the `pattern-ok` directives that answer for nothing."""
    from . import logic_programs
    cfg = current()
    # A record's own programs' atoms are read here as a pattern's matches
    # are, so one directive and one staleness rule answer for both (ADR-185).
    local = set(logic_programs.classes(cfg))
    reported = {n for n, p in cfg.patterns.items() if p.report} | local
    dated = {n for n in reported - local if cfg.patterns[n].dated}
    out = Findings()
    docs = ref_status.load_docs()
    every = {d.path for d in docs.values()}
    # A match may stand on a file a role names (`roles:`), and that file is
    # where it is reported and acknowledged.
    every |= {p for paths in cfg.role_files().values() for p in paths}
    acks = _acks(every)
    if not reported and not acks:
        return out
    used: set[tuple[Path, int]] = set()
    # Per code-naming directive, the codes it has answered with.
    spent: dict[tuple[Path, int], set[str]] = {}
    matches_by = pattern_rules.reported(cfg)
    if local:
        matches_by.update(logic_programs.reported(cfg))
    for name, matches in matches_by.items():
        for nodes in matches:
            first = docs.get(nodes[0])
            path = first.path if first else cfg.root / nodes[0]
            if first is None and not path.is_file():
                # A program's atom may stand on no document: reported at
                # the config, never dropped (DP-015).
                if name in local:
                    out.rows.setdefault(name, []).append(
                        logic_programs.row_without_document(name, nodes))
                continue                               # pragma: no cover
            answering = []
            for d in acks.get(path, ()):
                names, codes = _parts(d)
                held = codes & set(nodes[1:])
                if name in dated and d.expires is None:
                    continue
                if name in names and (not codes or held):
                    answering.append(d)
                    spent.setdefault((d.path, d.line), set()).update(held)
            if answering:
                out.acknowledged += 1
                used.update((d.path, d.line) for d in answering)
                continue
            out.rows.setdefault(name, []).append(
                _row(path, nodes, file=first is None))
    for path, found in acks.items():
        for d in found:
            where = f"{cfg.rel(path)}:{d.line}"
            if problem := directives.problems(d):
                out.stale.append(f"{where}: {problem}")
            elif unknown := sorted(_parts(d)[0] - reported):
                out.stale.append(
                    f"{where}: `{ACK}` names {', '.join(unknown)}, which is "
                    f"no pattern declared `report: true` nor a class a "
                    f"`logic:` program reports")
            elif d.expires is None and (wants := sorted(_parts(d)[0] & dated)):
                out.stale.append(
                    f"{where}: `{ACK}` names {', '.join(wants)}, which "
                    f"takes only an acknowledgement that expires "
                    f"(`acknowledgement: dated`) — give it `until <date>`")
            elif (path, d.line) not in used:
                out.idle.append((d, None))
                out.stale.append(
                    f"{where}: `{ACK}: {', '.join(d.args)}` answers for no "
                    f"match — the pattern no longer matches here")
            elif idle := sorted(_parts(d)[1] - spent.get((path, d.line),
                                                         set())):
                names = ", ".join(sorted(_parts(d)[0]))
                out.idle.append((d, frozenset(idle)))
                out.stale.append(
                    f"{where}: `{ACK}: {names}` names {', '.join(idle)}, "
                    f"which is in no match here — drop it from the "
                    f"directive")
    for rows in out.rows.values():
        rows.sort()
    return out


def headline(name: str, count: int) -> str:
    pattern = current().patterns[name]
    says = pattern.blurb or f"`{pattern.match}`"
    return (f"{count} match(es) of the pattern `{name}` — {says} "
            f"(`{ACK}: {name}` in the first document acknowledges one)")
