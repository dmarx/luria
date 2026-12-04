---
status: Proposed
title: 'A template reads relations from either side, as every other reader does'
version: 1
tags:
- architecture
- mechanism
date: '2026-12-04'
summary: >-
  A view's template reads relations through `held/4`
  (`logic/relations.lp`), the reading that chains, patterns, invariants and
  reliance share. So a relation stated only on its converse side is seen
  before `luria link --fix` writes the other half. A reference attribute
  (`d.rests_on`) gives what the document's file states, in its order, then
  what `held/4` adds. New globals `inbound(doc, *fields)` and
  `outbound(doc, *fields)` give every relation landing on a document or
  leaving it, and `dependents(doc)` gives the reliance closure's count. Each
  is asked once per render. Rejected: reading `edges.graph()`, the stored
  edges that feed the logic layer, and leaving attributes as the frontmatter
  states them.
influenced_by:
- ADR-130
---

# ADR-tmp6amhn: A template reads relations from either side, as every other reader does

## Context

`logic/relations.lp` reads a declared relation from either side: document
C stands in relation F to X when C's field F names X, or when X names C in
F's declared converse. Chains, patterns (`match`), the invariants and the
reliance closure all read that, as `held/4`. A one-sided statement
therefore reads correctly everywhere before `luria link --fix` completes
it ([DP-004](../principles.d/DP-004.md): one reading, the same everywhere).

A template did not read it. A reference attribute read the document's
frontmatter only. A relation stated only on the other side (B names A in
the converse) was visible to `match()` and to the lint, but invisible as
`a.rests_on`. A template had no way to ask what lands on a document. So a
view that maps part of the record had to scan every document of every
scheme for the fields that name its members. In nucleation that is about 6
seconds of template time per page, repeated for each of 44 pages, and it
still missed the converse-only statements. nucleation's readings-by-line
template carries a comment working around the gap by hand.

A first version of this change gave templates `inbound` and `outbound` over
`edges.graph()`. That is the stored edges, the input the fact store turns
into `ref_value`, not the derived reading. It would have been a second,
weaker reading of the relations beside `held/4`. The owner caught it before
it was pushed.

## Decision

- **`relations.held()`** indexes the `held/4` rows both ways, by the
  document standing in a relation and by the document it lands on. It is
  rebuilt only when the derivation is, because `logic.derive` returns the
  same rows while the facts are unchanged.
- **A reference attribute** gives the codes the file states, in their
  order, then the codes `held/4` adds for that field, in code order. A
  single-valued field gives the first. Codes that resolve to nothing are
  kept as before, as strings.
- **`inbound(doc, *fields)` and `outbound(doc, *fields)`** give `Link`s
  (`relation`, `doc`) from the same index, optionally filtered by field.
- **`dependents(doc)`** gives the reliance closure's count
  (`reliance.dependents()`), the count the pending report ranks by and
  `load_bearing` measures.
- **Once per render.** Each of these is asked once per render and held by
  the render. Asking for a derivation fingerprints the record (a `stat` of
  every document), and a template asks per member. Documents that `resolve`
  builds are held per render too. So is Jinja's source-line mapping, which
  every recorded read asked for again. Together these took a 2,800-line page
  from 51 s to 3.9 s.

## Alternatives considered

- **Reading `edges.graph()`.** It is the stored edges, indexed. It misses
  the converse-only statement, and it is a second reading of what
  `held/4` decides. This was the first version, and it was rejected.
- **Leaving attributes as the frontmatter states them** and offering
  `held/4` only through `inbound`/`outbound`. Then `d.rests_on` and
  `outbound(d, 'rests_on')` would disagree, and a template author would have
  to know which one tells the truth.
- **Only `match()`.** A pattern can already ask for both sides. But a map of
  a line asks for every relation of every member, and a pattern per member
  is a solve per member.

## Consequences

- A template that read a reference attribute may now render more: the
  relations stated on the other side. That is the fix, and it is visible.
  nucleation's readiness line gains, for example, `complements CLAIM-1288`
  on CLAIM-571, stated on CLAIM-1288 only.
- `edges.graph()` still serves the site's backlinks and the export. Both
  draw the stored edges both ways, so a converse-only statement shows on
  both pages under the converse's name. Whether they should read `held/4`
  is a separate question.
- Verified by `tests/test_view_edges.py`. Each route is tested with a
  relation stated only on its converse side, along with stored order first,
  filtering, the closure count, an edit seen by the next render, and a
  refused code. The full suite passes.
