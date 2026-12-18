---
status: 'Proposed'
title: 'A view renders only what a reader can use, and only when its inputs changed'
version: 1
tags:
- mechanism
- docs
date: '2026-12-18'
summary: >-
  Proposed. Two limits on generated views. When: `luria lint` stops
  rendering every view to check it. `luria index` renders a view only when a
  document it read, or the membership of a set it selected from, changed
  since its last rendering, which already records what it read. What: a
  shipped page is bounded. A scheme's index lists its groups with counts,
  the entries still open and the most recent ones, not one row per document,
  and a page over a size budget is a report, acknowledged where the view is
  declared. A record that wants an exhaustive page declares that view
  itself. On nucleation one index page is 6.3 MB, views are 31.5 MB of
  `docs/`, and rendering them is the largest single cost of a lint.
  Rejected: paginating (the same bytes, rendered and committed), excluding
  pages from the site, and a hard cap that fails the build.
influenced_by:
- ADR-130
- ADR-147
- ADR-149
- ADR-161
---

# ADR-tmpar2ql: A view renders only what a reader can use, and only when its inputs changed

## Context

Views were designed when a record had hundreds of documents. A scheme's
index is a table of every document it holds, and a per-term view renders
every member of every term. At nucleation's size (dmarx/nucleation at
383bdc68, 14,412 documents) both have outgrown their readers:

- `docs/` holds 31.5 MB in 148 files. `docs/literature/README.md` is **6.3
  MB**, one row for each of 4,352 works. The indexes of theory, notes and
  claims are about 2 MB each. Of the 27 per-line pages, the largest is 0.9 MB,
  and the two reports `reference-status` and `pending-decisions` are 0.7 MB
  each.
- The vocabularies are not small enough to make a page per term cheap.
  `topics` has 81 terms, `works` 33 and `lines` 27. A page per term that
  lists every member is the whole corpus again, split 27 or 81 ways.
- `luria lint` renders every view, in the thread pool, to check that the
  templates render and that no view transcludes a retired document
  (`view_reads.retired_rows`). In a profile of a 6 min 16 s lint, rendering
  is about 108 s on the main thread and about 200 thread-seconds in all,
  more than any other phase.
- In git, views are 47.6 MB of nucleation's 168.4 MB history once both are
  packed tightly, and they were 162 of the 324 MB GitHub served on a clone.
  460 bot commits regenerate them.

[ADR-161](ADR-161.md) settled that a value page exists only if a view declares it. This
decision applies the same question to every page and to every run: who reads
it, and does it need rendering now.

## Decision

**When: a view renders only when its inputs changed.**

- `luria lint` does not render views. It checks that each template parses
  and that each view's declaration is well formed. Whether a template
  renders, and what a rendering transcludes, is checked by the rendering
  itself in `luria index`, which runs on the default branch
  ([ADR-068](ADR-068.md)) and on demand.
- A rendering already records which documents it read ([ADR-130](ADR-130.md),
  `view_reads`). `luria index` keeps that record with the page's digest
  under the cache of the scan decision ([ADR-tmp5xf5t](ADR-tmp5xf5t.md)). It re-renders a page only
  when a document it read changed, or when a scheme or vocabulary it
  selected from gained or lost a member. The second condition is what makes
  this safe: a new document that would join a page is not among what the
  page read last time.
- `luria index --check` answers from the same record, and renders only the
  pages it cannot clear from it.

**What: a shipped page is bounded, and an exhaustive page is declared.**

- The shipped scheme index stops being a table of every document. It lists
  the scheme's groups with their counts, the entries not yet settled (the
  statuses the scheme does not treat as in force), and the most recent N.
  The full listing is a query, through `luria export` or the site
  ([ADR-149](ADR-149.md)), not a markdown page.
- The shipped per-value and per-term templates are bounded the same way:
  counts and the members that need attention, not every member.
- Every page has a size budget, set under `views:` with a default that
  luria ships. A page over it is a report, `oversized-views`, failable
  through `lint.fail_on` like the other reports. It is acknowledged on the
  view's declaration with a reason, because whether a large page is worth
  its size is a judgement.
- A record that wants an exhaustive table declares a view with a template
  that renders one, as a record declares a value view under [ADR-161](ADR-161.md). luria
  ships that template, so the old index is one declaration away.

Journal books are out of scope. They are dated and append-only, and when
they are consumed is [ADR-145](ADR-145.md)'s question.

**Open, to settle before this is accepted:** the default N, the default
budget, and whether the budget is in bytes or in rows.

## Alternatives considered

- **Paginate the exhaustive pages.** Every byte is still rendered,
  committed and published, so render time and repository size stay as they
  are. It only splits one unread page into fifty unread pages.
- **Keep the pages and exclude them from the site.** [ADR-161](ADR-161.md) rejected this
  for value pages, for the same reason: they are still generated and linked,
  and the exclusion list has to be kept in step by hand.
- **Stop committing views ([ADR-149](ADR-149.md)).** This is orthogonal. It removes
  views from git history, a saving of 28% on nucleation when both versions
  are tightly packed. It does not shorten a lint, and it does not make a
  6.3 MB table readable. Both decisions can be taken.
- **A hard size cap that fails the build.** Whether a page is too large for
  its readers depends on the readers. Under this record's rule for checks,
  a finding that needs judgement is a report with an acknowledgement, not a
  failure.
- **Keep rendering views in lint, and only speed it up.** The render checks
  templates against the record, which `luria index` already does, on the
  branch where views land. Doing it on every lint doubles the largest cost
  to check something the generation job checks anyway.

## Consequences

- A record upgrading loses its exhaustive index tables unless it declares
  them. As with [ADR-161](ADR-161.md), an upgrade step (`luria upgrade full-indexes`)
  declares the views that reproduce the old pages, for records that want
  them.
- A template error or a retired transclusion is found in `luria index`, not
  on a pull request's lint, unless the pull request changes a template. In
  that case lint renders that view alone. This is a later signal for one
  class of error, in exchange for not rendering every view on every lint.
- The re-render condition depends on recording a selection as well as what
  was read. A template that reaches documents by a route the record does not
  capture would be missed, so the view engine has to record every route,
  and a test renders each example warm and cold and compares the output.
- Nothing here has been measured yet. The first implementation reports a
  lint's time with and without rendering on nucleation, and the size of
  nucleation's `docs/` under the bounded templates.
