---
status: 'Proposed'
title: 'A value page exists only because a view renders it'
version: 1
tags:
- docs
date: '2026-12-08'
summary: >-
  views.NAME.each accepts SCHEME.field: the view renders one page per value of a field the scheme's index groups by, from luria:scheme-value.md.j2 or a project template. Without such a view no value page is rendered or linked; the index names each value with its count, and the old pages are deleted as orphans. schemes.X.templates is refused, and luria upgrade value-views declares the views that reproduce a record's old pages. Rejected: an off switch on the scheme, excluding the pages from the site, and expanding field views at config load.
influenced_by:
- ADR-147
---

# ADR-tmpzjlw1: A value page exists only because a view renders it

## Context

[ADR-147](ADR-147.md) made each generated page a template luria ships. Its first
application, the per-value page of a grouped field, added a way to swap
the template (`schemes.X.templates: {value: PATH}`). Whether the pages
existed was not up to the project: `luria index` wrote one for every value
of every field an index groups by.

Nucleation shows what that costs. Its per-value pages were 1,450 pages and
59 of the 178 MB its Pages build stages, and Quartz ran out of heap on them.
Nothing in its configuration could say that it did not want them. The
workaround was to generate them anyway and exclude them from the site, which
leaves pages nobody asked for in `docs/` and links pointing at them.

## Decision

- **A value page exists only because a view renders it.** `views.NAME.each`
  accepts `SCHEME.field`, a field the scheme's index groups by. The view
  renders one page per value the index lists, at its output with the value
  for `{term}`, from `luria:scheme-value.md.j2` or the project's own
  template. The values come from the documents, so the view is expanded
  when the record is read, not when the configuration is loaded. A pinned
  one is refused, because its pages come and go with the values.
- **Without the view, nothing renders or links a value page.** The index
  still names each value with its count, unlinked. A document's site page
  shows the value as text, and lists backlinks through the field one per
  document ([ADR-157](ADR-157.md) counts them only into a page a view renders).
- **The directories stay luria's.** `<view>/<field>/` is still owned, so
  pages left from before are orphans, and the next `luria index` deletes
  them.
- **`schemes.X.templates` is refused.** The refusal names the view that
  replaces it. `luria upgrade value-views` declares, for each grouped field
  with no view, the view that renders the pages the record had, at their
  old paths, and folds a `templates.value` into it.

## Alternatives rejected

- **An off switch on the scheme** (`templates: {value: false}`). This keeps
  the pages implicit and makes the project opt out of each one. A page
  would exist because luria assumed it was wanted, which is the assumption
  this decision removes.
- **Excluding the pages from the site** (`site.exclude`). This removes the
  cost from Quartz, but the pages are still generated and still linked from
  every index, and the list has to be kept in step with the fields by hand.
- **Expanding a field view when the configuration is loaded**, like a
  vocabulary's. Reference targets and open values are only known from the
  documents, so the expansion would need the record before the
  configuration exists.

## Consequences

Upgrading drops a record's value pages until it declares the views. Running
`luria upgrade value-views` restores them unchanged, apart from the stamp,
which now names the template. A view's pages render through the view
engine. Luria's own template is not linked again, since its rows are already
linked; a project's template is linked in its own frame, as every view is.
A page may now render anywhere the project chooses, and the index and the
site link to it there.
