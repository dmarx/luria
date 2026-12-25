---
status: Proposed
title: "luria builds no site; mantle's site action publishes the record"
version: 1
tags:
- views
- site
date: '2026-12-25'
summary: >-
  `luria site`, the Quartz vault it staged, `actions/site` and the `site:`
  table are removed. luria's own Pages and the init template's run mantle's
  site action. The action exports the record with the record's own luria
  (`luria: -e .` here, `luria>=3` in the template), so the site is read by the
  luria that wrote it. `site:` is refused by name, and `luria upgrade
  publication` deletes it, moving its `title` to views.yaml `title`. The
  lint findings that read `site:` go with it (`unlinked-site`, and the
  warning that `site.exclude` withheld cited pages), and so does the README
  `site` region. Rejected: keeping `luria site` beside mantle's site (two
  sites of one record, [DP-004](../principles.d/DP-004.md)); carrying `site:` across as config mantle
  reads (it names Quartz's knobs, which mantle's site does not have); and
  keeping the branding keys until mantle can brand a site.
---

# ADR-tmpln78x: luria builds no site; mantle's site action publishes the record

## Context

The owner ruled that each luria renderer is removed once mantle reaches
parity. `luria site` was the last: it staged the record as a Quartz vault
([ADR-042](ADR-042.md)), and luria's Pages and the init template's built that vault
with `actions/site`. mantle's site already serves the record's lists,
documents, edges, graph and search. Its one gap was the docs: it could not
serve markdown that is not a record document. That gap closed when the
docs became a scheme ([ADR-tmpagb93](ADR-tmpagb93.md)) and mantle's site gained a Docs part.

Three things kept `luria site` from simply being deleted:

- mantle's action pinned luria 2.5.0, so a record on 3.0 would be exported
  by an older luria than the one it runs;
- the site's title came from luria's `site.title`;
- the lint had two findings, and the README had a region, that read
  `site:`.

## Decision

- **`luria site` goes**, with `site.py`, `site_page.py`, `site_perf.py`,
  `actions/site` and their tests.
- **luria's Pages and the template's run `dmarx/mantle`**, pinned to the
  commit the Docs workflow publishes with. The action's new `luria` input
  is a pip spec installed after mantle: `-e .` for luria's own record, and
  `luria>=3` in the template. The site is then read by the luria that wrote
  the record.
- **`site:` is refused by name** at load, the way 3.0 refuses every key
  that asks luria for a page. `luria upgrade publication` deletes it and
  moves `site.title` to views.yaml `title`, which mantle's site reads. The
  rest of `site:` (branding, `exclude`, `page_title`, `social_cards`) names
  Quartz's knobs and has no place in mantle's site, so the upgrade names it
  as left.
- **The findings that read `site:` go:** `unlinked-site` and the
  `cite = "page"` warning about `site.exclude`.
- **The README `site` region goes too.** `luria index` fills it no more,
  and a README that still has one is told so on every run rather than left
  silently stale ([DP-001](../principles.d/DP-001.md)).

## Alternatives considered

- **Keep `luria site` beside mantle's site.** Two sites of one record would
  disagree, each about the other, with no one to say which is right
  ([DP-004](../principles.d/DP-004.md)).
- **Carry `site:` across as config mantle reads.** Its keys are Quartz's:
  a theme palette in Quartz's colour names, social cards, a page-title
  template for Quartz's explorer. Carrying them would make mantle answer to
  a generator it never used. Only `title` means the same thing in both, so
  only it moves.
- **Keep the branding keys until mantle can brand a site.** A key nothing
  reads is worse than a refused one: it reads as working
  ([DP-015](../principles.d/DP-015.md)). luria's own site loses its icon, logo and palette until
  mantle has a place for them, which is mantle's to add.

## Consequences

- One site, mantle's, for luria and for every record the template
  scaffolds.
- luria's own site loses its branding for now (icon, logo, palette), and
  Quartz's backlinks, local graph and social cards. mantle's site has
  backlinks on each document page, and a graph of its own.
- `test_every_example_stages_its_own_site` goes with staging. It caught a
  constitution example that cited a document scheme's source by filename,
  which a site never published. mantle's site serves a document by its
  code, so that link now fails only where lint already checks it: the
  target exists on disk.
- When accepted, this supersedes [ADR-042](ADR-042.md). The status change is the
  owner's.
