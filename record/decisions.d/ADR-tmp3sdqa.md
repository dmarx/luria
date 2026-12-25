---
status: Proposed
title: 'The status reports become a composition, and the two the lint already reports are dropped'
version: 1
tags:
- views
- record
date: '2026-12-25'
summary: >-
  luria 3.0 writes no status reports, which is [ADR-171](ADR-171.md)'s "remove at parity"
  applied to them. Pending decisions becomes a composition the record lays
  out: a passage for its prose, and SQL over mantle's `groups` and
  `citations` tables for its rows. It stays at the same path, so the README
  badge still lands on it, now by finding the views.yaml binding named
  `pending-decisions`. Reference status and unbound lineage are dropped,
  because `luria lint` already reports their rows as warnings, each with
  its sites. `paths.reports` is refused by name, and `luria upgrade
  publication` deletes it. Rejected: re-implementing unbound lineage in
  mantle SQL (a second implementation of a rule luria's clingo program
  decides, [DP-004](../principles.d/DP-004.md)); exporting the invariant findings for mantle to lay out
  (the export would grow a table of lint output to feed a page that
  repeats the lint); and keeping the reports in luria through 3.x.
---

# ADR-tmp3sdqa: The status reports become a composition, and the two the lint already reports are dropped

## Context

[ADR-171](ADR-171.md) moves every rendered page to mantle and removes each luria renderer
once mantle reaches parity with it. Until 3.0, luria wrote three status
reports into `paths.reports`:

- **pending-decisions**: every document whose status is in its scheme's
  `pending:` group, with its date and how many sites cite it;
- **reference-status**: citations of documents not in force, codes that
  resolve to nothing, and the directives that excuse them;
- **unbound-lineage**: relations and lines that declare an `invariant` and
  share no value in it.

Only the first one is a query. Its rows are a filter on status, a date and
a count of citations, all of which the export already holds. The other two
already appear in the lint. Since [#311](https://github.com/dmarx/luria/issues/311), the invariant findings have been
`luria lint` classes (`unbound-relations`, `unbound-lines`), and the
citation findings have been its warnings, each listing its sites beneath.
Each of those two reports was a second rendering of something the lint
already prints.

## Decision

1. **Pending decisions is a composition.** The record files a passage with
   the page's prose and binds it in `views.yaml` as `files.pending-decisions`
   (`layout: composition`). Its rows are SQL over two tables mantle provides:
   - `groups`, which says which status words are in each scheme's group, so
     one query covers every scheme in that scheme's own words;
   - `citations`, the export's citation sites.

   A passage may name a list of queries, so one page can show its scope, its
   count, its table per scheme and its uncited list. This record's own page
   ([SEC-006](../passages.d/SEC-006.md)) has the same table rows and the same uncited list as luria's
   last report, byte for byte.
2. **The badge finds its page by binding name.** The README badge links the
   page `views.yaml` binds as `pending-decisions`. A record that binds none
   gets the count alone, never a link to a page nothing writes.
3. **Reference status and unbound lineage are dropped.** Nothing replaces
   them because nothing needs to: the lint prints their rows already.
4. **`paths.reports` is refused by name**, with what replaces each report.
   `luria upgrade publication` deletes the key and says the same, and
   `luria reports` is gone.

## Alternatives considered

- **Re-implement unbound lineage in mantle SQL.** The edge check is easy to
  write in SQL. The line check needs connected components and the
  intersection of their values, and luria already decides it in
  `logic/invariants.lp`. A SQL copy would be a second implementation of a
  rule that has to agree with the first, which is exactly what [DP-004](../principles.d/DP-004.md)
  rules out. When the two disagreed, the page and the lint would contradict
  each other about the same record.
- **Export the invariant findings for mantle to lay out.** The rule would
  keep one implementation, but `luria export` would gain a table of lint
  output only to feed a page that repeats the lint. The lint is where a
  project can fail, mute or baseline these rows, so a page of them adds a
  place to read and no new way to act.
- **Wait for dmarx/luria#379 and move reference status too.** Its rows
  (each citation's standing and what clears it) are not in the export yet.
  Waiting would keep a luria renderer for a page whose content the lint
  already prints.
- **Keep the reports in luria through 3.x.** The owner ruled "remove at
  parity" ([ADR-171](ADR-171.md) v2). Pending decisions is at parity, and the other two
  never needed a page.

## Consequences

- A record that wants a pending-decisions page writes its own passage and
  SQL. `docs/how-to/publishing.md#pending-decisions` gives the recipe, and
  this record's `views.yaml` is a worked copy. The `luria init` template
  ships no such page, so a new record's badge is a bare count until it binds
  one.
- The *Relied on* column the report showed under `reliance:` is not in
  this record's page, because neither this record nor nucleation declares
  `reliance:`. A record that does can add the column with a recursive
  query over `held`. `luria lint`'s `load-bearing` row still counts the
  dependents.
- With the reports directory gone, luria owns no view directory outright.
  `adr_index.view_dirs` is always empty, so the orphan sweep and
  `check_view_dirs` check nothing. A stray stamped page is still caught by
  the stamps lint (`luria/stamps.py`). Removing the dead sweep is follow-up
  work.
- [ADR-032](ADR-032.md)'s reasons still hold: the badge lands on a committed page that
  explains its number. What changed is who writes that page.
