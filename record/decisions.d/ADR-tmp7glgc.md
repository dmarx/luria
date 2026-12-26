---
status: Proposed
title: "luria reads the record, and docs/ is the publication's"
version: 1
tags:
- docs
- views
- record
date: '2026-12-26'
issue: '#483'
influenced_by:
- ADR-021
- ADR-171
- ADR-177
summary: >-
  luria stops reading `paths.docs`. Its reference scan, the lint's
  citation counts and `repair`'s directive pruning read the record's
  sources, the agent files at the root and `code.globs`, and no longer
  every markdown file under `docs/`, which since [ADR-177](ADR-177.md) holds only what
  mantle and luria write. The docs-index check goes with it: the index and
  its pages are both mantle's output. `paths.docs` is left naming only
  where luria writes the record description and the configuration
  reference, and is retired when those two move to mantle, which they do
  over data `luria export` carries. Rejected: keeping the scan and
  completing its exclusion list (a projection of views.yaml that has
  already drifted, [DP-003](../principles.d/DP-003.md)); pointing `paths.docs` at an empty directory
  (moves the two pages and leaves the scan in place); a separate key for
  where luria writes (outlives its two users); and a lint that fails on a
  hand-written page under `docs/`.
---

# ADR-tmp7glgc: luria reads the record, and docs/ is the publication's

## Context

`paths.docs` came with luria's first commit, when `docs/` held
everything: the decisions, hand-written prose, and the views luria
generated. It did three jobs from the start, and still does:

1. **The root of the scan.** `doc_refs.doc_files` reads every markdown
   file under it. The reference checks, the lint's citation counts,
   `luria link`, `repair`'s pruning of stale directives and `concretize`
   all read that list. `Config.is_generated` takes the views back out.
2. **The docs-index check.** `docs/README.md` must link every page under
   `paths.docs`, minus the directories luria knows are views.
3. **Where luria writes** `record.md` and, in its own tree,
   `configuration.md`.

[ADR-021](ADR-021.md) moved the sources to `record/` and left `docs/` for "prose + every
generated view". The hand-written prose was the only reason left to scan
it. [ADR-177](ADR-177.md) made that prose DOC documents in `record/docs.d/`, which mantle
writes back to `docs/`. Since then everything under `docs/` is output, and
the scan reads only what luria then has to subtract.

The subtraction is a projection of views.yaml, and it has drifted. A
binding written once per term (`output: docs/briefs/{term}.md`) is not on
`is_generated`'s list. In nucleation, luria scans 87 files under `docs/`,
and mantle writes 86 of them; the other is `docs/README.md`. Two of the
pages mantle writes carry a `pattern-ok-file:` directive copied from their
source passage, and the directive applies to the source, not the page.
`repair` prunes it from the page as stale, and the next `mantle publish`
writes it back. On nucleation's main that is two bot commits per promotion
(49817fca, 12aab56b, 1fca9652 on 2026-12-26), on a page with two
writers, against [DP-002](../principles.d/DP-002.md).

The docs-index check is the same mismatch from the other side. Under
3.0, it checks mantle's work. In nucleation, it is also what made a hand
edit of `docs/README.md` necessary (dmarx/nucleation#1200).

## Decision

1. **luria reads the record, not the publication.** `doc_files` becomes
   the agent files at the root, the fragment targets, every scheme's,
   fragment directory's and journal's sources, and the files `code.globs`
   names. It stops reading `paths.docs`. `is_generated` still removes
   what a writer stamps, for the root files and any glob that reaches an
   output.
2. **The docs-index check is removed.** The index and the pages are
   mantle's output, and a page reaches its readers through the
   publication's own maps ([ADR-177](ADR-177.md)'s docs map).
3. **`paths.docs` names only where luria writes its two pages** while it
   still writes them, and it is no longer a scan root.
4. **Those two pages move to mantle, and `paths.docs` is retired.**
   `luria export` carries the loaded configuration, which the record
   description is a projection of, and, in a tree that owns the schema,
   the schema the configuration reference projects. mantle lays each out
   at the path views.yaml binds, as it does every other page ([ADR-171](ADR-171.md)'s
   remove-at-parity). After that, the loader refuses `paths.docs` with a
   message naming views.yaml.
5. **A hand-written page under `docs/` is a DOC.** A record that still
   keeps one converts it the way luria's own pages were converted
   ([ADR-177](ADR-177.md)). Until it does, the page goes unread. The changelog says so
   under Breaking, and `luria upgrade` lists each markdown file under
   `paths.docs` that no writer stamped, so the drop is announced rather
   than silent ([DP-015](../principles.d/DP-015.md)).

## Alternatives considered

- **Keep the scan and complete the exclusion list.** Add `{term}`
  patterns to `is_generated`, and whatever binding shape comes next. The
  list is a hand-kept copy of views.yaml, and it has already drifted once
  ([DP-003](../principles.d/DP-003.md)). It would also go on reading 86 files in nucleation only to
  discard them.
- **Point `paths.docs` at a directory mantle does not write.** This works
  in config today, but it treats the symptom. It moves `record.md` and the
  docs-index check along with the scan root, and the next record that
  keeps the default scans mantle's pages again.
- **A separate key for where luria writes.** This would keep the scan off
  `docs/` with no code change to the pages. But the key would exist for
  two renderers already scheduled for removal, and would then need its own
  retirement.
- **A lint that fails on a hand-written page under `docs/`.** Under
  [ADR-021](ADR-021.md) and [ADR-177](ADR-177.md) such a page is always wrong. But the fix is a
  conversion that needs judgement, not a mechanical one, so it does not
  meet the bar for a new lint check. A one-time listing at upgrade gives
  the signal without a standing check that has to know which directory to
  watch.
- **Status quo.** The briefs keep flip-flopping on every promotion, and
  every new per-term binding is another file luria edits behind mantle.

## Consequences

- nucleation's churn stops without a nucleation change, once it moves to a
  luria with item 1. luria's own tree loses nothing: it scans 0 files under
  `docs/` today.
- `docs/README.md` in nucleation becomes unread until it is filed as a
  passage or DOC. That is the conversion the upgrade listing names, and
  nucleation's follow-up.
- `lint.check_docs_index`, `INDEX_EXEMPT` and their tests go, along with
  the init template's scaffolded `docs/README.md`: the starter views.yaml
  binds the docs index.
- The `{term}` gap in `is_generated` is fixed regardless, since a
  per-term binding can write outside `docs/` and a glob can reach it.
- `luria export` gains the configuration (and, where the tree owns it,
  the schema), and mantle gains the two layouts. Until mantle reaches
  parity, luria keeps writing both pages at `paths.docs`.
- This settles the "drop the generated-path exemptions" item on
  dmarx/luria#483 for `docs/`. The view checks on that issue are
  unaffected.
