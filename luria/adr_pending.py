#!/usr/bin/env python3
"""Report ADRs still awaiting a decision, oldest first (ADR-035).

This is a library: `luria lint` prints its headline as a warning and
`luria reports` writes the full table as markdown (ADR-030). The standalone
console report survives for the odd interactive dig:

    python -m luria.adr_pending                     # the table
    python -m luria.adr_pending --stale-days 30     # a tighter "overdue" line
    python -m luria.adr_pending --as-of 2026-08-03  # fixed clock, for tests

`Proposed` and `Deferred` are the two statuses that describe an *open* question:
"we haven't decided" and "we decided not to decide yet". Both are legitimate —
[ADR-003](../record/decisions.d/ADR-003.md) added `Deferred` precisely
so postponement could be stated rather than faked. What neither status records is
*how long*, and that is the whole signal: a decision proposed a week ago is
pending, the same one a year later is either overdue or was quietly settled in
code and never written down. The status field can't drift toward the truth on its
own, because nothing about "still Proposed" ever fails.

Which words are open is the record's to say (ADR-tmp2q8cm): `pending:`
names a status group, and each scheme declaring that group is covered in
its own words — a lead list's `Open` and `Parked` as readily as a decision
log's `Proposed` and `Deferred`. A record that declares none reads those
two built-in words until the upgrade step declares them for it.

So the report supplies the missing axis — age — and one more that turns a list
into a priority: how often the ADR is cited. An old proposal nothing references
is a stalled idea; an old proposal 32 files cite is a decision the codebase has
already made without saying so.

The count here is every citation, acknowledged or not, because an acknowledged
one still means the codebase depends on the answer. The reference-status report lists only
the unacknowledged ones, so its total is smaller — the headline names both so
the two reports visibly reconcile.

A third axis, when the record names one: **reliance**. With `reliance:` set
to the fields that carry dependence, each row carries the count of documents
that transitively depend on it (`reliance.py`), and the table ranks by that
count, age breaking ties — an open question forty claims rest on is the
first thing to decide, however young it is. Unset, the order is the one
above, exactly.

Like the non-Active reference report this ships beside, it warns by default
and fails only when `lint.fail_on` says so (ADR-035). An ADR can be
legitimately open for a long time; only a human can say which of these is
overdue.
"""

from __future__ import annotations

import datetime as dt
import sys
from dataclasses import dataclass
from pathlib import Path

from . import adr_index as builder
from . import ref_status
from .config import current

# The built-in words, read only by a record that declares no `pending:`
# group; they go when the upgrade step has declared one for every record.
UNDECIDED = ("Proposed", "Deferred")
DEFAULT_STALE_DAYS = 90


@dataclass(frozen=True)
class Pending:
    code: str                # `ADR-012`, `DP-004` — every scheme, not just one
    number: int
    status: str
    title: str
    date: dt.date | None
    cites: int
    unacknowledged: int      # of those, the ones the reference report still lists
    path: Path
    # Transitive dependents along `reliance:` fields; None when the record
    # names no such field, so "not counted" never reads as "nothing".
    dependents: int | None = None

    def age(self, today: dt.date) -> int | None:
        return None if self.date is None else (today - self.date).days

    def is_stale(self, today: dt.date, stale_days: int) -> bool:
        age = self.age(today)
        return age is not None and age >= stale_days


def _date(meta: dict) -> dt.date | None:
    raw = meta.get("date")
    if isinstance(raw, dt.date):
        return raw
    try:
        return dt.date.fromisoformat(str(raw))
    except (TypeError, ValueError):
        return None


def undecided(scheme) -> frozenset[str]:
    """The statuses that mark `scheme`'s documents undecided: the words of
    the `pending:` group the scheme declares on `status` — none, when it
    declares no such group — or the built-in two when the record declares
    no `pending:` at all."""
    name = current().pending
    if not name:
        return frozenset(UNDECIDED)
    return next((g.tags for g in scheme.tag_groups
                 if g.field == "status" and g.name == name), frozenset())


def covered() -> tuple[dict[str, tuple[str, ...]], list[str]]:
    """(scheme → its undecided words, sorted) for the schemes the report
    covers, and the prefixes of those it does not."""
    words = {p: tuple(sorted(undecided(s)))
             for p, s in current().schemes.items()}
    return ({p: w for p, w in words.items() if w},
            [p for p, w in words.items() if not w])


def pending() -> list[Pending]:
    """Every undecided document in every scheme, oldest first; undated ones
    last — a document with no `date:` can't be aged, which is itself worth
    seeing.

    Not just decisions. A `Proposed` principle is an open question in exactly
    the same way, and a report that covered one scheme would go quietly blind
    the day a project configured a second (ADR-018)."""
    cited = ref_status.scan().cited
    counted = bool(current().reliance)
    if counted:
        from . import reliance
        relied = reliance.dependents()
    rows = []
    for scheme in current().schemes.values():
        words = undecided(scheme)
        if not words:
            continue
        for doc in builder.load_scheme(scheme):
            status = doc.status_value
            if status not in words:
                continue
            sites = cited.get(doc.code, [])
            rows.append(Pending(doc.code, doc.number, status, doc.title,
                                _date(doc.meta), len(sites),
                                sum(1 for c in sites if c.excused_by is None),
                                doc.path,
                                relied.get(doc.code, 0) if counted else None))
    if counted:
        return sorted(rows, key=lambda r: (-r.dependents, r.date is None,
                                           r.date, -r.cites, r.code))
    return sorted(rows, key=lambda r: (r.date is None, r.date, -r.cites, r.code))


def table(rows: list[Pending], today: dt.date, stale_days: int) -> list[str]:
    if not rows:
        return []
    width = max(len(r.title) for r in rows)
    code_width = max(len(r.code) for r in rows)
    counted = any(r.dependents is not None for r in rows)
    relied = f"{'relied':>6}  " if counted else ""
    lines = [f"{'age':>6}  {'status':<8}  {'code':<{code_width}}  "
             f"{relied}{'cites':>5}  title"]
    for r in rows:
        age = r.age(today)
        mark = "!" if r.is_stale(today, stale_days) else " "
        relied = f"{r.dependents or 0:>6}  " if counted else ""
        lines.append(
            f"{(f'{age}d' if age is not None else '?'):>6}{mark} {r.status:<8}  "
            f"{r.code:<{code_width}}  {relied}{r.cites:>5}  {r.title[:width]}"
        )
    return lines


def headline(rows: list[Pending], today: dt.date, stale_days: int) -> str:
    if not rows:
        return "pending decisions: none — every document is decided"
    ages = [a for a in (r.age(today) for r in rows) if a is not None]
    stale = sum(1 for r in rows if r.is_stale(today, stale_days))
    undated = sum(1 for r in rows if r.date is None)
    loud = sum(1 for r in rows if r.unacknowledged)
    parts = [f"{len(rows)} undecided document(s)"]
    if ages:
        parts.append(f"oldest {max(ages)} days")
    if stale:
        parts.append(f"{stale} over {stale_days} days")
    if undated:
        parts.append(f"{undated} undated")
    # Printed next to the reference report's count, these two look like an
    # off-by-one and are not: that report only lists documents with an
    # UNACKNOWLEDGED citation, which is exactly this number.
    if loud != len(rows):
        parts.append(f"{loud} with unacknowledged references")
    if any(r.dependents for r in rows):
        top = max(rows, key=lambda r: r.dependents or 0)
        parts.append(f"most relied on {top.code} "
                     f"({top.dependents} dependent(s))")
    return "pending decisions: " + ", ".join(parts)


def run(stale_days: int = None, as_of: str = None) -> None:
    """The pending-documents table on the console. --as-of fixes the clock
    (for tests); --stale-days tightens the overdue marker."""
    stale_days = current().stale_days if stale_days is None else stale_days
    today = dt.date.fromisoformat(as_of) if as_of else dt.date.today()
    rows = pending()
    print(headline(rows, today, stale_days), file=sys.stderr)
    for line in table(rows, today, stale_days):
        print(f"  {line}", file=sys.stderr)
    # A report, not a gate.


if __name__ == "__main__":
    import fire
    fire.Fire(run)
