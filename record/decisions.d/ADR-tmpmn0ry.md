---
status: Proposed
title: 'A view renders once per term of a vocabulary'
version: 1
tags:
- config
- mechanism
date: '2026-12-04'
summary: >-
  A view may name a vocabulary in `each:`. It then renders once per term, into
  the output whose file name spells the term as `{term}`, and its template
  reads that term as `term`. Each page is a view of its own, named
  `NAME/VALUE`, so it is pinned and reported by that name. The directory the
  pages land in is the generator's, so a page whose term is gone is an orphan.
  Every half-written form is refused at load: `each` without the placeholder,
  the placeholder without `each`, the placeholder in a directory, and a term
  that is no file name. Rejected: one view entry per page, one page that
  loops over the vocabulary, a free-form `context:` table, fanning out over a
  query, and generating the pages with a script.
influenced_by:
- ADR-130
---

# ADR-tmpmn0ry: A view renders once per term of a vocabulary

## Context

A view ([ADR-130](ADR-130.md)) is one template rendered into one file. A record
that wants the same page for each value of a field has three ways to get it,
and each costs something.

- **One view entry per value.** Each entry is a small wrapper that sets the
  value and includes the shared template. Every new value means editing the
  config and adding a wrapper. That is a hand-maintained projection of the
  vocabulary, which is the drift [DP-003](../principles.d/DP-003.md) names.
- **One page looping over the vocabulary.** nucleation has 16 or more works,
  and each work's page lists dozens of members. On one page, that is a
  scroll nobody uses.
- **A script outside luria.** nucleation renders its per-line map from a
  Python script, `scratch/formal/line_view.py`, and writes an executive
  summary from it. A per-work map needs the same thing again, keyed on
  `works:` rather than `lines:`. That is a second implementation of what a
  view is for ([DP-004](../principles.d/DP-004.md)).

The scheme index already renders one page per value of a grouped field.
What it cannot do is let a project write that page.

## Decision

A view takes an optional key `each:`, naming a vocabulary.

    views:
      work:
        each: works
        template: record/views.d/work.md.j2
        output: docs/works/{term}.md

- **Expansion.** At load, the view expands to one view per term, named
  `work/<value>`. Its output is the declared output with `{term}` replaced by
  the value. Pinning, the lint's reports and `luria views` see each page
  under its own name, so endorsing one work's manuscript map does not endorse
  the others.
- **The template's context.** The template reads the term as `term`, with
  the same `value`, `label` and `blurb` that `vocabulary()` gives. It selects
  members with the functions it already has, for example
  `docs("CLAIM", works=term.value)`.
- **Orphans.** The directory the pages land in belongs to the generator, as
  a scheme's tag directory does. A page whose term was removed from the
  vocabulary is an orphan: `luria index` deletes it and `--check` reports it.
  This is load-bearing. Without it, a retired work's page would go on reading
  as current.
- **Refusals.** Each half-written form would render something that looks
  like a page, so each is refused at load, naming the view
  ([DP-015](../principles.d/DP-015.md)):
  - `each` without `{term}` in the file name would write every term into one
    file, with the last term winning;
  - `{term}` without `each` would write one file literally named `{term}.md`;
  - `{term}` in a directory would leave no single directory to own;
  - a term with a `/`, a `\` or a leading dot is no file name.

## Alternatives considered

- **One view entry per page.** This is the status quo. It works today, and
  it is the drift described above: a new term needs a config edit to get a
  page.
- **One page that loops over the vocabulary.** This also works today. It is
  right for an index of the terms, and a record can still declare one beside
  the per-term pages, in the same directory. It is wrong as the only page,
  because a reader wants one work, not all of them.
- **A free-form `context:` table on a view.** A view could take literal
  values, and a project could declare one view per value with them. That
  makes the wrappers shorter but keeps one config entry per value, so it is
  the same drift in less text.
- **Fanning out over a query** (`each: docs('CLAIM', status='Active')` or a
  pattern). This is more general, and it would give one page per document.
  But a page per document is what the scheme index already does, and a query
  as a key is a second expression language in the config. A vocabulary is
  the closed, declared set that a fan-out needs, and it already has labels
  and blurbs to title the pages with. If a record needs a fan-out over
  documents, that is a separate decision.
- **Generating the pages with a script.** This is what nucleation does now.
  It duplicates luria's reading of the record outside luria, and its output
  is neither linked by the fixer nor checked for staleness.

## Consequences

- nucleation can retire its per-line and per-work script in favour of two
  views. Its lines and its works are both vocabularies, so `each: lines` and
  `each: works` cover both, one template each.
- The pages' directory belongs to the generator. A project cannot keep a
  hand-written file there, because it would be reported as an orphan, as in
  any other generated directory. An index page for the directory goes there
  as another view.
- An empty vocabulary declares no pages. That is not refused: a vocabulary
  with no terms yet is a legitimate state, and the vocabulary itself is what
  says so.
- Verified by `tests/test_view_each.py`: one view per term, each page reading
  its own term, the stamp naming the shared template, a retired term's page
  reported as an orphan, every refusal above, and pinning by the page's name.
