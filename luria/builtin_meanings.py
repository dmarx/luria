# luria/builtin_meanings.py
"""Where a record still leans on a status meaning luria supplies.

No status word has built-in meaning (ADR-167). Until the keys that carried
one are removed, three readers fall back to it where the record declares
nothing:

- the pending report reads `Proposed` and `Deferred` when `pending:` is
  unset (`adr_pending.undecided`);
- the successor rule reads a scheme's `retires_on` when the successor field
  states no status rule (`statuses.retiring`);
- a view's `docs(prefix, in_force=...)` reads the scheme's `active` word.

A fallback reads exactly like a declaration (DP-015), and each one stops
working when the keys go. So `builtin-meanings` reports each one in use, and
`luria upgrade declared-meanings` writes the declaration it stands for. Both
read this module, so the upgrade writes exactly what the class reports.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .config import current

UPGRADE = "luria upgrade declared-meanings"

# `docs("ADR", in_force=True` — the prefix as a literal, and the flag.
_IN_FORCE = re.compile(
    r"""docs\(\s*(?P<q>['"])(?P<prefix>[A-Za-z]+)(?P=q)(?P<rest>[^()]*?)"""
    r"""\bin_force\s*=\s*(?P<flag>True|False)""")


@dataclass(frozen=True)
class Successor:
    prefix: str
    field: str
    word: str
    # Whether the scheme holds the field at all: without one there is
    # nowhere to write the rule, and the record has to declare the field.
    declared: bool


@dataclass(frozen=True)
class InForce:
    path: Path
    line: int
    prefix: str
    flag: bool
    start: int
    end: int


def pending_words(cfg=None) -> dict[str, list[str]]:
    """Per scheme, the built-in undecided words its vocabulary holds, when
    the record declares no `pending:`; {} once it does."""
    from .adr_pending import UNDECIDED
    from .statuses import vocabulary
    cfg = cfg or current()
    if cfg.pending:
        return {}
    out = {}
    for prefix, scheme in cfg.schemes.items():
        if not scheme.dir:
            continue
        words = [w for w in UNDECIDED if w in vocabulary(scheme)]
        if words:
            out[prefix] = words
    return out


def successors(cfg=None) -> list[Successor]:
    """The schemes whose retiring status comes from `retires_on`, because
    the successor field states no status rule."""
    from .statuses import successor_field
    cfg = cfg or current()
    out = []
    for prefix, scheme in cfg.schemes.items():
        # The loader refuses a `retires_on` its vocabulary does not hold.
        word = scheme.retires_on
        if not scheme.dir or not word:
            continue
        field = successor_field(scheme)
        if not field:
            continue
        ref = next((r for r in scheme.references if r.field == field), None)
        rule = getattr(ref, "required_when", None)
        if rule is not None and rule.on == "status" and rule.values:
            continue
        out.append(Successor(prefix, field, word, ref is not None))
    return out


def in_force_calls(cfg=None) -> list[InForce]:
    """Each `docs(prefix, in_force=...)` call in a view template the record
    owns. A template luria ships names no `in_force`."""
    cfg = cfg or current()
    out = []
    seen = set()
    for view in cfg.views.values():
        path = view.template
        if not isinstance(path, Path) or path in seen or not path.is_file():
            continue
        seen.add(path)
        text = path.read_text(encoding="utf-8")
        for m in _IN_FORCE.finditer(text):
            out.append(InForce(path, text.count("\n", 0, m.start()) + 1,
                               m.group("prefix").upper(),
                               m.group("flag") == "True",
                               m.start(), m.end()))
    return out


def rows() -> list[str]:
    """One line per fallback in use, for the `builtin-meanings` class."""
    cfg = current()
    out = []
    if pending_words(cfg):
        out.append(f"luria.yaml: `pending:` is unset, so the pending report "
                   f"reads the built-in Proposed and Deferred (`{UPGRADE}` "
                   f"declares them)")
    for s in successors(cfg):
        fix = (f"`{UPGRADE}` declares it" if s.declared else
               f"declare `{s.field}` on {s.prefix} with a `required_when`")
        out.append(f"luria.yaml: schemes.{s.prefix}: `{s.field}` states no "
                   f"status rule, so `retires_on: {s.word}` decides what "
                   f"retires a document ({fix})")
    for c in in_force_calls(cfg):
        out.append(f"{cfg.rel(c.path)}:{c.line}: `in_force=` reads "
                   f"{c.prefix}'s `active` word (`{UPGRADE}` names a group "
                   f"instead)")
    return out
