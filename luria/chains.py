# luria/chains.py
"""A relation walked transitively: the lines of a chain (#171).

`edges.py` reads a reference field as a typed relation and the site shows
each page's neighbours. Neighbours answer "what is next to this document".
They do not answer *what sequence is this document a step in*, which is the
question worth reading — and the question the documents themselves were
answering, one hand-written paragraph each, once per participant.

That is not a stylistic complaint. In the record this was built for, two
notes each ended with a sentence saying two rival designs had never been
compared. True when written, false three weeks later, corrected in two places
— found because one person happened to read both notes the same afternoon. A
third note describing the same line would have been a third place, and would
have been missed. Prose duplication does not decay because people are
careless; it decays because nothing points at the copies.

**The field carries the sequence; the prose carries the argument.** A chain
rendered mechanically is shallower than the paragraphs it replaces — "A
extends B" loses "free mixing is what made B unstable, and constraining it is
the whole point". So a chain's page (mantle's `chain` layout, luria ADR-171)
shows the order, the status and the title, and nothing else: each document
keeps explaining its own step, and stops restating the whole line. This
module walks the lines; luria writes no page of them.

Two shapes, and the difference is about rendering, not about truth:

- `relation` is the **spine**. A extends B means B came first, so the page
  nests A under B and the section reads oldest first.
- `sibling` is the **cross-link**, rendered "alongside" — a rival that
  succeeds nothing still belongs in the family, and shows there through it.
  One from another family shows in both, and the two stay apart (#210).

Both are read through `relations.edges()`, which unions a relation with its
declared converse. That is why a one-sided declaration renders correctly
before anyone runs the fixer: the page shows the family the moment the fact
is stated anywhere, and `luria link --fix` makes the documents agree on disk
afterwards.

What is *symmetric*, and whether one side may be written from the other, is
not this module's question — a declared pair is one-sided or it is not,
whether or not any chain walks it. That lives in `relations.py`, and so does
the finding for it. What stays here is the cycle: a succession that loops has
no earliest step, which is a statement about the sequence and nothing else.
It is also the one finding no fixer can repair, because which of two steps
came first is not recoverable from the data.

**A pattern stands in for a field (#371).** `relation` and `sibling` may
name a declared path pattern, which relates two documents of this scheme
through documents of another — a claim to the claims it follows from,
through the inference that concludes it. Its two ends are the edge, and the
walk below cannot tell it from a field. One thing only a pattern has reaches
the page: the named inner nodes a step went *through*.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .adr_index import Adr, load_scheme
from .config import current
from .contract import codes_of
from . import pattern_rules, relations


@dataclass
class Line:
    """One weakly-connected sequence: an ordered spine, plus the documents
    attached to it by a cross-link, which may be on another line's spine."""
    spine: list[Adr] = field(default_factory=list)
    alongside: list[Adr] = field(default_factory=list)
    # Each spine member's distance from a root, for the rendered nesting.
    depth: dict[str, int] = field(default_factory=dict)
    # The parent each step renders *under*. The page indents by depth, so
    # nesting only reads correctly when a step is emitted directly after
    # this one; `_order` is what guarantees that. A step with several
    # parents renders under one of them and names the rest.
    under: dict[str, str] = field(default_factory=dict)
    also: dict[str, list[str]] = field(default_factory=dict)
    # Which of the chain's relations holds each edge, as (step, parent) to
    # field names, so a parent named in `also` is named by its relation and
    # not by a word the chain may not walk.
    via: dict[tuple[str, str], list[str]] = field(default_factory=dict)

    @property
    def members(self) -> list[Adr]:
        return self.spine + self.alongside


def _codes(doc: Adr, name: str, contract) -> list[str]:
    """The codes one relation field holds on one document. A shape the
    contract rejects is the lint's finding, not this walk's — reading it as
    empty here keeps one mistake reported in one vocabulary."""
    spec = next((f for f in contract.fields if f.name == name), None)
    if spec is None:
        return []
    return codes_of(spec, doc.meta.get(name))


def _load(chain) -> tuple[dict[str, Adr], dict[str, list[str]],
                          dict[str, list[str]]]:
    """Every document of the chain's scheme, and its two relations, keyed by
    code.

    Every target lands, and neither filter here is what makes that true: a
    reference to a code that does not resolve is dropped by `relations.edges`
    as the contract's finding rather than an edge, and a relation that leaves
    the scheme entirely is refused when the chain is declared (ADR-106, #272). This
    used to claim a filter it did not have, and a cross-scheme chain reached
    `lines_of` with targets that were never loaded."""
    scheme = current().schemes[chain.scheme]
    docs = {d.code: d for d in load_scheme(scheme)}
    # One spine, spelled by one relation or several (#211). Unioned before
    # the walk, so every step below reads a spine that does not know how
    # many fields filled it — which is what keeps ordering, depth and cycle
    # reporting identical whether a record signs its succession or not.
    held: dict[str, set[str]] = {}
    via: dict[tuple[str, str], list[str]] = {}
    for field in chain.relation:
        for code, targets in _edges(chain, field).items():
            held.setdefault(code, set()).update(targets)
            for target in targets:
                via.setdefault((code, target), []).append(field)
    apart = _edges(chain, chain.sibling) if chain.sibling else {}
    spine = {code: sorted(held.get(code, ())) for code in docs}
    cross = {code: sorted(apart.get(code, ())) for code in docs}
    return docs, spine, cross, via


def _edges(chain, name: str) -> dict[str, set[str]]:
    """One relation the chain walks: a reference field, or a pattern by its
    two ends (#371). The loader refuses a name that is both."""
    if name in current().patterns:
        return pattern_rules.edges(name)
    return relations.edges(chain.scheme, name)


def _patterns(chain) -> list[str]:
    """The patterns this chain walks, spine then sibling."""
    names = [*chain.relation, *([chain.sibling] if chain.sibling else [])]
    return [n for n in names if n in current().patterns]


def _components(codes: list[str], neighbours: dict[str, set[str]]
                ) -> list[list[str]]:
    """Maximal weakly-connected groups, in the order their earliest member
    appears — so the page's sections are stable across runs."""
    seen: set[str] = set()
    out: list[list[str]] = []
    for start in codes:
        if start in seen or not neighbours[start]:
            continue
        group, stack = [], [start]
        seen.add(start)
        while stack:
            code = stack.pop()
            group.append(code)
            for other in sorted(neighbours[code]):
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        out.append(sorted(group))
    return out


def _depths(group: list[str], spine: dict[str, list[str]]) -> dict[str, int]:
    """Distance from a root, longest-path so a step never renders above
    something it extends. Bounded by the group's size, which is what keeps a
    cycle from spinning here rather than being reported."""
    depth = {c: 0 for c in group if spine[c]}
    for _ in range(len(group)):
        changed = False
        for code in group:
            if not spine[code]:
                continue
            want = max(depth.get(p, 0) for p in spine[code]) + 1
            if want > depth[code]:
                depth[code], changed = want, True
        if not changed:
            break
    for code in group:
        depth.setdefault(code, 0)
    return depth


def _order(group: list[str], spine: dict[str, list[str]],
           depth: dict[str, int]) -> tuple[list[str], dict[str, str],
                                           dict[str, list[str]]]:
    """The spine in render order: every step immediately after the parent it
    nests under.

    Sorting by `(depth, code)` is not enough, and the way it fails is silent.
    The page carries nesting as indentation, so a step at depth d+1 reads as
    a child of whatever step at depth d preceded it — which, under a plain
    sort, is whichever one happened to sort last. One group with two roots,
    or one step with two parents, and the page asserts a descent nobody
    declared. Found in `anthology-of-the-sota`, where Kimi Linear rendered
    as a descendant of Mamba-3 because Gated DeltaNet has two parents.

    So: choose one parent per step — the deepest, ties broken by code, so a
    step nests under the most specific thing it extends — and emit each
    subtree depth-first from its root. The other parents are real and are
    returned to be named rather than dropped."""
    kids: dict[str, list[str]] = {c: [] for c in group}
    under: dict[str, str] = {}
    also: dict[str, list[str]] = {}
    for code in sorted(group):
        parents = [p for p in spine[code] if p in depth]
        if not parents:
            continue
        best = sorted(parents, key=lambda p: (-depth[p], p))[0]
        under[code] = best
        kids[best].append(code)
        rest = sorted(p for p in parents if p != best)
        if rest:
            also[code] = rest
    order: list[str] = []
    def emit(code: str) -> None:
        order.append(code)
        for kid in sorted(kids[code], key=lambda c: (depth[c], c)):
            emit(kid)
    for code in sorted(group, key=lambda c: (depth[c], c)):
        if code not in under:
            emit(code)
    # A cycle leaves its members unreachable from any root; they are the
    # `rows()` finding, and dropping them here would hide it.
    order += [c for c in sorted(group, key=lambda c: (depth[c], c))
              if c not in order]
    return order, under, also


def lines_of(chain) -> list[Line]:
    """Every sequence in one chain, spines ordered oldest first.

    A document is on the spine when it extends something or something
    extends it; one attached by a cross-link renders alongside. Both
    the page and `walk()` come through here, so the view and the query
    cannot disagree about what a line contains."""
    docs, spine, cross, via = _load(chain)
    out: list[Line] = []
    for family, guests in _families(docs, spine, cross):
        depth = _depths(family, spine)
        order, under, also = _order(family, spine, depth)
        out.append(Line(spine=[docs[c] for c in order],
                        alongside=[docs[c] for c in guests],
                        depth=depth, under=under, also=also,
                        via={edge: fields for edge, fields in via.items()
                             if edge[0] in family}))
    return out


def _families(docs, spine: dict[str, list[str]], cross: dict[str, list[str]]
              ) -> list[tuple[list[str], list[str]]]:
    """(spine members, documents alongside) for each line (#210).

    The spine alone makes a family. A document on no spine stands alongside
    in every family it is a sibling of, with whatever else it is joined to
    off any spine; a document on another family's spine stands alongside by
    itself. So a comparison across two families shows in both and joins
    neither. Siblings touching no family are a line of their own."""
    def joined(held, keep) -> dict[str, set[str]]:
        near: dict[str, set[str]] = {c: set() for c in docs}
        for code, others in held.items():
            for other in others:
                if keep(code) and keep(other):
                    near[code].add(other)
                    near[other].add(code)
        return near
    succeeds = joined(spine, lambda c: True)
    on_spine = {c for c in docs if succeeds[c]}
    beside = joined(cross, lambda c: True)
    off = joined(cross, lambda c: c not in on_spine)
    loners = {c: g for g in _components(sorted(docs), off) for c in g}
    out, placed = [], set()
    for family in _components(sorted(docs), succeeds):
        guests: set[str] = set()
        for code in family:
            for other in beside[code] - set(family):
                guests.update([other] if other in on_spine
                              else loners.get(other, [other]))
        placed |= guests
        out.append((family, sorted(guests)))
    out += [([], group) for group in _components(sorted(docs), off)
            if not placed & set(group)]
    return sorted(out, key=lambda line: min(line[0] or line[1]))


def walk() -> list[Line]:
    """Every sequence in every declared chain."""
    return [line for chain in current().chains.values()
            for line in lines_of(chain)]


def rows() -> list[str]:
    """A succession that loops: always wrong, mechanically detectable, and
    not repairable — which of two steps came first is not in the data.

    A relation stated on only one side used to be reported here too. It
    moved to `relations.py`, because it is a fact about the relation and not
    about any chain that happens to walk it: a declared pair is one-sided or
    it is not, whether or not a page renders it."""
    cfg = current()
    found: list[str] = []
    for chain in cfg.chains.values():
        docs, spine, _, _ = _load(chain)
        for code in sorted(docs):
            for reached in sorted(_reaches(code, spine)):
                if code in spine[reached] and code < reached:
                    found.append(
                        f"{cfg.rel(docs[code].path)}: {_spine(chain)} "
                        f"makes a cycle — {code} and {reached} each come "
                        f"before the other, so neither is the earlier step")
    return sorted(set(found))


def _spine(chain) -> str:
    """The chain's spine relations, as prose — `` `extends:` `` for the
    common case and `` `extends:` and `corrects:` `` for a signed one. One
    implementation, because the cycle finding and the page header name the
    same thing and drifting apart would be a small lie in two voices."""
    patterns = current().patterns
    fields = [f"`{f}` (`{patterns[f].match}`)" if f in patterns
              else f"`{f}:`" for f in chain.relation]
    if len(fields) < 3:
        return " and ".join(fields)
    return ", ".join(fields[:-1]) + f" and {fields[-1]}"


def _reaches(start: str, spine: dict[str, list[str]]) -> set[str]:
    """Every code reachable from one, following the spine. Visited-guarded,
    so a cycle terminates rather than being discovered by recursion depth."""
    seen: set[str] = set()
    stack = list(spine[start])
    while stack:
        code = stack.pop()
        if code in seen:
            continue
        seen.add(code)
        stack.extend(spine.get(code, ()))
    return seen


