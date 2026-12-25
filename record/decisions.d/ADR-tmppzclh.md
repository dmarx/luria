---
status: Proposed
title: "luria fills no README regions; the README is a page mantle writes"
version: 1
tags:
- views
date: '2026-12-25'
issue: '#482'
summary: >-
  `luria index` filled three marked README regions: the badge counts
  ([ADR-018](ADR-018.md)), a BibTeX entry from `CITATION.cff`, and the line naming where
  `luria site` published the record. All three go, with the modules that
  filled them (`badges`, `citation`, `readme`). A README is a page like any
  other, written whole by mantle from its document ([ADR-177](ADR-177.md)). The badge is
  dropped, not ported as a mantle query. A README that still holds a marked
  region keeps its text, and `luria index` names the region on every run.
  Rejected: keeping the region code for records whose README is
  hand-written, and porting the badge. When accepted it supersedes [ADR-018](ADR-018.md).
---

# ADR-tmppzclh: luria fills no README regions; the README is a page mantle writes

## Context

Until 3.0, `luria index` rewrote parts of the README in place, between
`<!-- luria:NAME -->` markers: the pending-decision badge
([ADR-018](ADR-018.md)), a BibTeX block derived from `CITATION.cff`, and, until
[ADR-178](ADR-178.md), the site line. That made the README a file with two writers:
a person for the prose, luria for the regions.

luria's own README is now a document of the record ([ADR-177](ADR-177.md)), written
whole by mantle, and its badge was a mantle query. That left the region
code with no use here and one remaining job: patching hand-written READMEs
in other records. The owner ruled that mantle generates the README and the
badges are dropped.

## Decision

- **The three region kinds go**, with `luria/badges.py`,
  `luria/citation.py`, `luria/readme.py` and their tests. `luria index`
  writes only the principles document, the record description and the
  configuration reference.
- **The badge is dropped, not moved.** luria's README loses the
  `readme-badges` query. The pending-decisions report it linked to stays,
  and so does the lint's pending-decisions line.
- **A README that still holds a region keeps its text.** `luria index`
  names each marked region on every run and says to keep its contents as
  prose or write the README with mantle ([DP-001](../principles.d/DP-001.md)). Nothing is deleted,
  because what a region holds is a person's to keep or drop.
- **The staleness check no longer reads the README.** `luria index --check`
  compares views and orphans only.

## Alternatives considered

- **Keep the region code for records whose README is hand-written.** It
  keeps two writers on one file ([DP-002](../principles.d/DP-002.md)), and keeps luria writing a page
  after 3.0 moved every other page to mantle. A record that wants a count
  in its README makes the README a document and puts a query in it.
- **Port the badge as a mantle query everywhere.** That is what luria's
  own README did for a day. The owner ruled the badge out instead.
- **Delete the marked regions on upgrade.** A region's text is the last
  thing luria wrote there, and it may be what the README still wants to
  say. Naming it costs a line per run. Deleting it loses text silently.

## Consequences

- A record on 3.0 with a badge or citation region keeps a frozen copy
  until someone removes the markers. The notice on each `luria index` says so.
- The citation block is no longer derived from `CITATION.cff`. GitHub's
  "Cite this repository" button still reads the file.
- [ADR-018](ADR-018.md) is superseded when this is accepted. Its status is the owner's
  to change.
