# luria/logic_programs.py
"""A record's own clingo programs, whose derived atoms are findings
(ADR-185).

    logic:
      orphans:
        program: logic/orphans.lp   # in the repository
        facts: [documents]          # the families it reads
        report:                     # the atoms that are findings
          uncited/1: A paper nothing cites.

luria decides things about a record's graph in clingo programs of its own
(`luria/logic/`). A record that wants a check no key says (a count, a
comparison across documents, two negations) writes one too, as a `.lp`
file in its repository, rather than waiting for a release or writing an
extension package.

**Held to luria's own rule.** A program is grounded through `logic.derive`,
alone, over the fact families it names and nothing else, and `derive`
refuses any program with other than exactly one answer set (stratified
Datalog: no choice, no disjunction, no constraint a record can violate).
That refusal is a lint violation naming the program, not a crash.

**Refused at load** (`declared`), so a config cannot run code or read
nothing in silence (DP-001, DP-015):

- `#script` anywhere in the text, and `#include`, which could pull in a
  file with one. The test is on the raw text, comments included: stripping
  comments first would let `"%"` in a string hide what follows it.
- a program that does not parse, a path outside the repository, a family
  luria does not provide, and a predicate of a family the program did not
  name (it would read nothing; `facts.INTERFACE` says which is whose).
- a `report` key that is not `predicate/arity`, or names a predicate the
  text never mentions.

**Findings.** Each reported atom is a warning class `<program>.<predicate>`,
gated by `fail_on`, `baseline` and `mute`; its rows are the atom's
arguments, read by `pattern_report` as a pattern's nodes are, so a row
stands at the document its first argument names and `pattern-ok:` there
acknowledges it, with the same staleness and pruning. A row whose first
argument is no document or file stands at `luria.yaml`, where only `mute`
and `baseline` reach it.

**Cost.** Each program is solved once per change to the facts it reads,
and timed under `solve logic:<name>` (`LURIA_TIMINGS`).
"""
from __future__ import annotations

import re
from pathlib import Path

_REPORT_KEY = re.compile(r"^([a-z_][A-Za-z0-9_']*)/(\d+)$")
_REFUSED = ("#script", "#include")


def _mentions(text: str, predicate: str, arity: int) -> bool:
    tail = r"\s*\(" if arity else r"(?![\w(])"
    return re.search(rf"(?<![\w']){re.escape(predicate)}{tail}", text) \
        is not None


def _parse(where: str, text: str) -> None:
    import clingo
    said: list[str] = []
    control = clingo.Control(["--warn=none"],
                             logger=lambda _code, msg: said.append(msg),
                             message_limit=5)
    try:
        control.add("base", [], text)
    except RuntimeError as why:
        detail = " ".join(" ".join(said).split()) or str(why)
        raise ValueError(f"{where}: the program does not parse — {detail}")


def declared(raw: dict, root: Path, taken: set[str]) -> dict:
    """`logic:` read and checked: name → `config.LogicProgram`. `taken` is
    every class name already spoken for (built-in classes, reported
    patterns, coverage rules), which a program's classes may not reuse."""
    from .config import LogicProgram
    from .facts import FAMILIES, INTERFACE
    out = {}
    for name, spec in (raw or {}).items():
        name, where = str(name), f"luria.yaml: logic.{name}"
        if not re.fullmatch(r"[A-Za-z_][\w-]*", name):
            raise ValueError(f"{where}: a program's name is a word (letters, "
                             f"digits, `_`, `-`), since it prefixes its "
                             f"classes as `{name}.<predicate>`")
        if not isinstance(spec, dict):
            raise ValueError(f"{where}: a program is a mapping with "
                             f"`program`, `facts` and `report`")
        if unknown := sorted(set(spec) - {"program", "facts", "report"}):
            raise ValueError(f"{where}: unknown key(s) {', '.join(unknown)}; "
                             f"a program takes `program`, `facts` and "
                             f"`report`")
        rel = str(spec.get("program") or "")
        path = (root / rel).resolve()
        if not rel or not path.is_relative_to(root.resolve()):
            raise ValueError(f"{where}.program: {rel or 'nothing'} — name a "
                             f"`.lp` file inside the repository")
        if not path.is_file():
            raise ValueError(f"{where}.program: no file {rel}")
        text = path.read_text(encoding="utf-8")
        for word in _REFUSED:
            if word in text:
                raise ValueError(
                    f"{where}: {rel} contains `{word}`, which luria refuses "
                    f"in a record's program — "
                    f"{'an embedded script runs arbitrary code' if word == '#script' else 'an included file is not checked'}"
                    f" (DP-001); even in a comment, since a comment cannot "
                    f"be told from a string safely")
        families = spec.get("facts") or []
        families = [families] if isinstance(families, str) else families
        if not isinstance(families, list) or not families:
            raise ValueError(f"{where}.facts: list the fact families the "
                             f"program reads ({', '.join(FAMILIES)})")
        if unknown := [str(f) for f in families if f not in FAMILIES]:
            raise ValueError(f"{where}.facts: luria provides no family "
                             f"{', '.join(unknown)} (families: "
                             f"{', '.join(FAMILIES)})")
        for family in sorted(set(FAMILIES) - set(families)):
            for predicate, arity in INTERFACE[family].items():
                if _mentions(text, predicate, arity):
                    raise ValueError(
                        f"{where}: {rel} reads {predicate}/{arity}, of the "
                        f"`{family}` family, which `facts` does not name — "
                        f"it would read nothing; add `{family}`")
        report = spec.get("report") or {}
        if not isinstance(report, dict) or not report:
            raise ValueError(f"{where}.report: map each atom that is a "
                             f"finding, as `predicate/arity`, to what it means")
        atoms: dict[str, str] = {}
        for key, blurb in report.items():
            m = _REPORT_KEY.match(str(key))
            if not m:
                raise ValueError(f"{where}.report: `{key}` — name an atom as "
                                 f"predicate/arity, as `uncited/1`")
            predicate, arity = m.group(1), int(m.group(2))
            if not _mentions(text, predicate, arity):
                raise ValueError(f"{where}.report: {rel} never mentions "
                                 f"`{predicate}`, so `{key}` could only ever "
                                 f"report nothing")
            cls = f"{name}.{predicate}"
            if cls in taken:
                raise ValueError(f"{where}.report: `{key}` would be the class "
                                 f"{cls!r}, which is already taken")
            atoms[str(key)] = str(blurb or "").strip()
        _parse(f"{where} ({rel})", text)
        out[name] = LogicProgram(name=name, program=rel,
                                 facts=tuple(dict.fromkeys(families)),
                                 report=atoms, _text=text)
    return out


def classes(cfg=None) -> tuple[str, ...]:
    """Every class the record's programs add, `<program>.<predicate>`."""
    from .config import current
    cfg = cfg or current()
    return tuple(f"{name}.{key.split('/')[0]}"
                 for name, p in cfg.logic.items() for key in p.report)


def _solve(program):
    from . import logic
    shows = "".join(f"\n#show {key}." for key in program.report)
    return logic.derive(extra=program._text + shows,
                        families=frozenset(program.facts),
                        label=f"solve logic:{program.name}")


def reported(cfg=None) -> dict[str, list[tuple[str, ...]]]:
    """class → each reported atom's arguments as strings, sorted. A program
    `derive` refuses reports nothing here; `violations` says why."""
    from . import logic
    from .config import current
    cfg = cfg or current()
    out: dict[str, list[tuple[str, ...]]] = {}
    for name, program in cfg.logic.items():
        try:
            derived = _solve(program)
        except logic.LogicError:
            continue
        for key in program.report:
            predicate, arity = key.split("/")
            rows = sorted(tuple(str(a) for a in args)
                          for args in derived.get(predicate, ())
                          if len(args) == int(arity))
            if rows:
                out[f"{name}.{predicate}"] = rows
    return out


def violations(cfg=None) -> list[str]:
    """A program with other than one answer set, as a lint violation that
    names it: its findings cannot be read, and a check that silently stopped
    reporting would read as a clean record (DP-015)."""
    from . import logic
    from .config import current
    cfg = cfg or current()
    out = []
    for name, program in cfg.logic.items():
        try:
            _solve(program)
        except logic.LogicError as why:
            out.append(f"luria.yaml: logic.{name} ({program.program}): {why}")
    return out


def headline(cls: str, count: int) -> str:
    from .config import current
    name, predicate = cls.split(".", 1)
    program = current().logic[name]
    key = next(k for k in program.report if k.split("/")[0] == predicate)
    says = program.report[key] or f"`{key}` in {program.program}"
    return (f"{count} finding(s) of `{cls}` — {says} (`pattern-ok: {cls}` in "
            f"the document its first argument names acknowledges one)")


def row_without_document(cls: str, args: tuple[str, ...]) -> str:
    return f"luria.yaml: logic.{cls.split('.', 1)[0]}: {', '.join(args)}"
