---
status: 'Proposed'
title: 'A pattern may write the field it derives, materialized as an undirected converse is'
version: 1
tags:
- config
date: '2026-12-07'
summary: >-
  patterns.<name>.writes names a field of the first node's scheme that each match's last node should be stored in. The lint reports each value not yet stored (unwritten-patterns) and luria link --fix appends it after the converse completion. Additions only. Rejected: read-time membership, removal against a HEAD baseline, and writing in luria repair alone.
influenced_by:
- ADR-156
---

# ADR-tmpwwqv6: A pattern may write the field it derives, materialized as an undirected converse is

## Context

Some membership follows from relations the record already states. In
nucleation's `ADR-164`, an entry tagged with one of five thread topics
belongs to the gamed-evaluators line. Nucleation chose to store that
membership on each entry rather than compute it in a view, so the lint,
chains and other tools see it too. Stored by hand, every new entry has to
remember. On a copy of nucleation, 39 entries filed on or after the
decision had not.

Since [ADR-tmpiakau](ADR-tmpiakau.md) a pattern can state such a membership over tags. What
was missing was a way to store what it derives.

## Decision

- **A pattern may declare `writes: <field>`.** Each match's last node
  should be stored in that field of its first node.
- **It is materialized as an undirected converse is** (`relations.py`).
  The lint reports each value not yet stored (`unwritten-patterns`, a
  warning a project may promote with `fail_on`). `luria link --fix` writes
  them, after the converse completion, so a relation completed in the same
  run counts.
- **The field must be able to hold it**, checked at load. It is a
  reference to the last node's scheme, or a field drawing from a vocabulary
  sourced from it ([ADR-156](ADR-156.md)), and it is `many`. A reference takes the
  readable code; a sourced field takes the term's slug.
- **Appended, never in place.** A derived value goes after what the
  document holds, so a primary membership is never displaced.
- **Additions only.** A stored value the pattern no longer derives may also
  have been asserted by a person, and nothing on disk says which, so it is
  left in place.

## Alternatives rejected

- **Computing membership at read time**, as a directed converse's derived
  side is. That is the view-only membership nucleation rejected for
  `ADR-164`: tools outside luria do not see it, and neither does the text
  of the entry.
- **Removal against a HEAD baseline**, as undirected converses do. It would
  mean solving the pattern against HEAD's tree, and even then a value that
  was derived at HEAD may also have been typed by a person. The cost is
  real and the result would be ambiguous.
- **Writing in `luria repair`**, so CI stores it on every pull request.
  Undirected converses are written by `link --fix` and not by CI, so moving
  one kind of materialization alone would split the rule. When CI should
  write either is one question for both (see Consequences).

## Consequences

- One pattern covers one first-node scheme, because a pattern takes one
  label per node. Nucleation's case took 8 patterns, one per scheme
  carrying `line` other than SYNTHESIS.
- A record whose CI runs only `actions/generate` (that is, `luria repair`)
  never gets these values written automatically, just as it never gets
  undirected converses written. On a copy of nucleation, that left 1,200
  one-sided relations. Whether `repair` should complete both is a separate
  decision.
