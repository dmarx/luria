---
# Don't copy this file by hand — run `luria new adr`, which assigns the
# identity and fills in the fields a machine can compute. WHICH identity
# depends on the scheme's `allocate` mode: `merge` (the default) mints a
# temporary code that `luria concretize` numbers where merges serialize
# (ADR-049), `filing` takes the next free number on the spot. The kinds are the
# config: every scheme, fragment directory and journal in luria.toml is one, so
# `luria new <kind>` works for a scheme the moment it is declared.
#
# Numbering is sequential and carries information (it's the order decisions were
# made). The filename is the code and nothing else; the title goes in `title:`
# below, where correcting it costs an edit rather than a rename plus every link
# (ADR-013).
#
# This frontmatter is the ONLY place these facts live. The index and the per-tag
# pages are generated from it (ADR-004) — never edit them by hand; mantle
# rebuilds them on the default branch.

# Active | Proposed | Deferred | Superseded | Rejected. Supersede when the
# CHOICE changes: set the old one to `status: Superseded`, name the successor
# in `superseded_by: ADR-tmpd9dg1` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: Proposed

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmpd9dg1:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'A chain''s line is what its spine joins, and a sibling stands beside it'

# Which revision of this decision's claim you are reading. Standard frontmatter
# for every scheme, and it moves rarely here: a decision that CHANGES is
# superseded by a new one, not edited. Bump it when the same choice is restated
# more broadly — scope widened, wording generalized — and say what changed in a
# `history:` entry. Shown in the index only when it is not 1.
version: 1

# Browsing categories, pushed down onto the decision itself. One is normal; more
# than one is fine. A tag not listed in tags.yaml still works.
tags:
- mechanism

date: '2027-01-01'

# Optional. The issue(s) this decision came from: '#123'.
issue: '#210'

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  A chain's line is what its spine joins. A document off every spine stands
  alongside in each line it is a sibling of, and one on another line's spine
  stands alongside in both, which stay two lines. A sibling used to join the
  lines it ran between, so one comparison across two families made them one
  section under the wrong root. Rejected: a per-chain setting, and reporting
  the merge without changing it.
influenced_by:
- ADR-083
- ADR-106
---

# ADR-tmpd9dg1: A chain's line is what its spine joins, and a sibling stands beside it

## Context

A chain built its lines over its spine and its sibling relation together
([ADR-083](ADR-083.md)). Within a family that is right: a rival that succeeds nothing still
belongs there. Across two it is not. In `dmarx/anthology-of-the-sota`, one
edge saying Kimi Linear was compared with RoFormer removed the Mamba section
and filed its members under RoFormer ([#210](https://github.com/dmarx/luria/issues/210)). The edge was true, and the record
declined to state it because of what it did to the page.

## Decision

- **The spine makes the line.**
- **A document on no spine** stands alongside in every line it is a sibling
  of, with the other off-spine documents it is joined to. Those joined to no
  line are a line of their own, as before.
- **A document on another line's spine** stands alongside as a guest, so a
  comparison across two lines shows in both.
- **A guest is no member.** The line-wide half of a chain's invariant
  ([ADR-106](ADR-106.md)) does not count it, since it belongs to another subject. The edge
  to it is still checked, as every edge a chain walks is.

luria walks the lines for its lint and mantle for the page, so both change.

## Alternatives considered

- **`sibling_joins: false` on a chain.** It keeps the old pages for a record
  that does nothing, but no record wants two families fused, and the setting
  would have to be found by whoever had just lost a section.
- **Report the merge and leave it.** Says a true edge is expensive and gives
  the author nowhere to put it.

## Consequences

- A record with a comparison across two lines sees one section become two.
- A document may appear on a page more than once.
- nucleation's literature chain goes from 97 lines to 99: two pairs of lines
  had each been shown as one. Its lint findings are unchanged.
