# luria/coverage.py
"""Coverage rules: every value of a vocabulary is named by some document
(ADR-183).

    coverage:
      line_without_summary:
        values: lines
        where: {status: [Active]}
        named_by: {scheme: EXEC, field: line, status: [Current]}
        blurb: An Active line with no current executive summary.

A record's vocabularies often promise a document per value that nothing
checks: every line of inquiry has a current executive summary, every work a
manuscript. The shape is always the same, a value exists and no document of
some scheme names it, and a reported pattern can say it only as a negated
path, and only for a sourced vocabulary.

**One program.** The rules are lowered to facts beside
`luria/logic/coverage.lp`, which reads the logic core's `doc`, `status` and
`value` facts and derives `uncovered/3`, solved once for every rule through
`logic.derive`. A field's values are compared as the record holds them, so
a sourced vocabulary's slug and a declared one's word are read alike.

**One class per rule, named after it,** so `lint.fail_on`, `lint.mute` and
`lint.baseline` name it as they name a reported pattern's; a name a
built-in class or a reported pattern has is refused at load.

**A row is the value's.** At its source document, where a sourced value
lives and where the person who would write its summary is looking:

    <!-- coverage-ok: line_without_summary — new this month -->

answers for that document's value under that rule. A declared value has no
document, so its row is at `luria.yaml` and only `mute` and `baseline`
answer for it. An acknowledgement that answers for nothing, or names no
rule, is reported under `stale-directives`, so it cannot rot.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import directives, ref_status
from .config import current
from .facts import _term

ACK = ref_status.COVERAGE_DIRECTIVE


@dataclass
class Findings:
    # rule name → unacknowledged rows, for each rule that has any
    rows: dict[str, list[str]] = field(default_factory=dict)
    acknowledged: int = 0
    stale: list[str] = field(default_factory=list)


def program(cfg=None) -> str:
    """The rules as facts for `coverage.lp`; "" for a record with none."""
    cfg = cfg or current()
    lines: list[str] = []
    for name, rule in cfg.coverage.items():
        r = _term(name)
        for value, term in (cfg.vocabularies.get(rule.values) or {}).items():
            code = (term or {}).get("code", "") if isinstance(term, dict) \
                else ""
            lines.append(f"coverage_term({r}, {_term(str(value))}, "
                         f"{_term(code)}).")
        lines += [f"coverage_where({r}, {_term(w)})." for w in rule.where]
        by = rule.named_by
        lines.append(f"coverage_by({r}, {_term(by.scheme)}, "
                     f"{_term(by.field)}).")
        lines += [f"coverage_by_status({r}, {_term(w)})." for w in by.status]
    return "\n".join(lines) + "\n" if lines else ""


def uncovered(cfg=None) -> dict[str, list[tuple[str, str]]]:
    """rule → (value, its document's code or "") for every value no document
    covers, sorted."""
    from . import logic
    cfg = cfg or current()
    text = program(cfg)
    if not text:
        return {}
    out: dict[str, list[tuple[str, str]]] = {}
    for rule, value, code in logic.derive("coverage", extra=text).get(
            "uncovered", ()):
        out.setdefault(rule, []).append((value, code))
    return {k: sorted(v) for k, v in out.items()}


def _names(d: directives.Directive) -> set[str]:
    return set(" ".join(d.args).replace(",", " ").split())


def findings() -> Findings:
    """Every rule's unacknowledged rows, the count acknowledged, and the
    `coverage-ok` directives that answer for nothing."""
    cfg = current()
    out = Findings()
    docs = ref_status.load_docs()
    acks: dict[Path, list[directives.Directive]] = {}
    for doc in docs.values():
        try:
            text = doc.path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):        # pragma: no cover
            continue
        if ACK in text and (found := directives.find(doc.path, text, {ACK})):
            acks[doc.path] = found
    if not cfg.coverage and not acks:
        return out
    used: set[tuple[Path, int]] = set()
    for rule, missing in uncovered(cfg).items():
        for value, code in missing:
            doc = docs.get(code) if code else None
            if doc is None:
                out.rows.setdefault(rule, []).append(
                    f"luria.yaml: vocabularies.{cfg.coverage[rule].values}."
                    f"{value}")
                continue
            answering = [d for d in acks.get(doc.path, ())
                         if rule in _names(d) and not directives.problems(d)]
            if answering:
                out.acknowledged += 1
                used.update((d.path, d.line) for d in answering)
                continue
            out.rows.setdefault(rule, []).append(
                f"{cfg.rel(doc.path)}: {code} ({value})")
    for path, found in acks.items():
        for d in found:
            where = f"{cfg.rel(path)}:{d.line}"
            if problem := directives.problems(d):
                out.stale.append(f"{where}: {problem}")
            elif unknown := sorted(_names(d) - set(cfg.coverage)):
                out.stale.append(
                    f"{where}: `{ACK}` names {', '.join(unknown)}, which is "
                    f"no coverage rule (`coverage:` in luria.yaml)")
            elif (path, d.line) not in used:
                out.stale.append(
                    f"{where}: `{ACK}: {', '.join(d.args)}` answers for no "
                    f"value — the value is covered now, or is not one the "
                    f"rule asks for")
    for rows in out.rows.values():
        rows.sort()
    return out


def headline(name: str, count: int) -> str:
    rule = current().coverage[name]
    by = rule.named_by
    says = rule.blurb or (f"a value of `{rule.values}` no {by.scheme} names "
                          f"in `{by.field}`")
    return (f"{count} value(s) uncovered by the rule `{name}` — {says} "
            f"(`{ACK}: {name}` in the value's document acknowledges one)")
