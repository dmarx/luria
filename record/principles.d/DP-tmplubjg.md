---
status: 'Active'
title: 'Complete the construct a case opens'
version: 1
tags:
- process
date: '2026-12-20'
influenced_by:
- ADR-135
- ADR-tmp2usqn
origin: >-
  A record needed "retired and not citable" on one pattern node, and the
  first design added `AND` alone, keeping `OR` out because no case asked for
  it. The owner asked why. The answer that had kept `OR` out since [ADR-135](../record/decisions.d/ADR-135.md),
  "a disjunction is two patterns", turned out to cost a reported pattern two
  warning classes, two baselines and two acknowledgement names for one rule.
summary: >-
  When a case asks for one member of a family of constructs, such as `AND`
  out of the boolean connectives, build the family, not the member. A
  half-built construct sends the next author around the gap, and the detour
  (two patterns, a script beside the record) costs more than the missing
  member would have. The case decides which construct the language takes on;
  completeness decides how much of it. The family is bounded by the
  guarantees the construct already keeps: completeness does not admit a
  member that breaks one.
---

# DP-tmplubjg: Complete the construct a case opens

A case decides *which* construct a language takes on. Once it does, take
the construct whole. Build the family it belongs to (the boolean
connectives, the comparison operators, both directions of a hop), not just
the one member the first case happened to use.

**Why.** A construct that is part-built looks finished. The next author
reaches for the missing member, finds it refused, and routes around the gap
with what the language already has. For a missing `OR`, that is two
patterns, which for a reported pattern means two warning classes, two
`fail_on` entries, two baselines and two `pattern-ok:` names for one rule.
Or the detour is a script beside the record, the second implementation
[DP-004](../record/principles.d/DP-004.md) warns against. Each detour is paid by every author who meets the
gap. Adding the member later costs a decision, a grammar change, a
lowering, a test file and a docs pass, all for a design that was settled
the first time. Building it with its family costs one more rule in a change
that is already open.

**Where it stops.** The family is bounded by the guarantees the construct
keeps, not by what a reader might like. A pattern node's comparisons stay
local to the node, and every program stays stratified with one answer set
([ADR-127](../record/decisions.d/ADR-127.md)). Within that bound, `AND` and `OR` together are one family. A
path-level `WHERE` that joins two nodes is a different construct, refused
on its own merits ([ADR-135](../record/decisions.d/ADR-135.md)), and completeness does not reopen it. Neither
does it reopen a negation over a closure, which breaks stratification.
"Complete" means closed under what the construct already does, not
general.

Applied here:

- **A node's inline comparisons** joined by `AND` and `OR` in one change,
  with parentheses and Cypher's precedence ([ADR-tmp2usqn](../record/decisions.d/ADR-tmp2usqn.md)). The case needed
  only `AND`.
- **The comparisons themselves** ([ADR-135](../record/decisions.d/ADR-135.md)) came as `<>`, `IN` and `NOT ...
  IN` together. Its two cases needed `<>` and `IN`: "unread" was written
  as a negated path to a NOTE `IN ['Read', 'Skimmed']`, so `NOT ... IN`
  was the family's, not a case's.

**The corollary people skip: say what is still out, by name.** A complete
construct has edges, and the refusals are how a reader finds them. `XOR`
and `NOT (...)` over a parenthesised condition are refused with the
rewrite that says the same thing, so the edge reads as a choice and not as
an omission.
