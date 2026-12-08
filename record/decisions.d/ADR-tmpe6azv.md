---
status: 'Proposed'
title: 'A field view expands into ordinary view pages'
version: 1
tags:
- docs
date: '2026-12-08'
summary: >-
  A view with each: SCHEME.field expands at render time into one ordinary view per value, through the same expansion every consumer of views uses. Each value page is then a view page like any other: luria views lists it, its reads are tracked, a collision with another view's page is refused, a render error names the page, and it carries the view stamp. Rejected: keeping a separate render path for value pages.
influenced_by:
- ADR-tmpzjlw1
---

# ADR-tmpe6azv: A field view expands into ordinary view pages

## Context

[ADR-tmpzjlw1](ADR-tmpzjlw1.md) made a value page exist only because a view renders it
(`each: SCHEME.field`). Its values come from documents, so the view
expands when it renders, not at config load as an `each: <vocabulary>`
view does. As first built, the field view had its own render path:
`views.outputs` and `views.errors` branched on `view.field` and called a
separate `render_page`. Everything else that reads views saw one view
where there were many pages. `luria views` listed the pattern. Reads
were not tracked per page. A page another view also wrote was not
caught, and a render error did not say which value broke. Two shapes
of view was the model reporting a distinction the code had stopped
expressing ([DP-016](../principles.d/DP-016.md)).

## Decision

`views.expand(view)` is the one expansion. A field view expands into
one ordinary `View` per value, named `NAME/value`, with its output, its
`{term}` and the value's context filled in
(`vocabularies.field_views`). Any other view expands to itself. Every
consumer, rendering, errors, `luria views`, read tracking and
`rendered_into`, iterates `expand`, so a value page is a view page like
any other ([DP-004](../principles.d/DP-004.md)).

Load-bearing details:

- The duplicate-output check for config-load views (`config.claims`)
  is shared with `expand`. A value page that lands where another view
  renders is refused when it renders, naming both.
- A value page now carries the view stamp, which names its template,
  like every other view page.
- The shipped template's rows are already linked, so it is not linked
  again. A project's own template still is.

## Alternatives considered

- **Keep the separate render path.** It worked. But every new consumer
  of views would have had to learn the second shape, and the ones that
  had not were already silently wrong about value pages.
- **Expand field views at config load.** This was rejected in
  [ADR-tmpzjlw1](ADR-tmpzjlw1.md) and still loses. Loading the config would have to read
  every document.

## Consequences

`luria views` lists every value page with its state. A collision or a
broken template names the page. Output is unchanged apart from the
stamp line: luria's own pages and the examples' regenerate otherwise
identical. The cost is that `expand` reads the record for each field
view, once per command that needs pages.
