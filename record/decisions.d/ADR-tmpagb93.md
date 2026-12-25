---
status: Proposed
title: 'The documentation is a scheme of the record, and mantle writes its pages'
version: 1
tags:
- docs
- views
- record
date: '2026-12-25'
summary: >-
  Every hand-written page under `docs/` becomes a document of a new scheme,
  DOC, in `record/docs.d/`, with a required, unique `path:` naming the file
  it is read at. mantle's `documents` binding writes each one back to that
  file, so readers find the pages where they always were, byte for byte
  below a stamp. A link between pages becomes a citation of the target's
  DOC, which mantle lands on the written file. This is the first step to
  dropping `luria site`: mantle's site cannot serve markdown that is not a
  record document, and now every page is one. The README and the site's
  separation of docs from record follow. Rejected: one views.yaml binding
  per page (a hand-maintained projection of the docs tree, [DP-003](../principles.d/DP-003.md)); keeping
  `luria site` for the docs alone; letting GitHub render `docs/` with no
  site; and splitting each page into section passages before anything
  needs a section's address.
---

# ADR-tmpagb93: The documentation is a scheme of the record, and mantle writes its pages

## Context

The owner ruled that each luria renderer is removed once mantle reaches
parity ([ADR-171](ADR-171.md)), and that `luria site` goes in favour of mantle's site.
`luria site` publishes every markdown file the repository holds: 267 pages,
59 of them user docs (the quickstart, the how-tos, the tutorials, the
concepts), with the README as the front page. mantle's site is a query
over the record. It renders a document of the record, a composition, a
list or a graph, but it has no route for a markdown file that is none of
these. Dropping `luria site` as things stand would take the documentation
site down with it.

The owner's direction: the documentation becomes addressed items of the
record; mantle writes the README and the docs as files where they belong,
and renders the website; the website keeps the docs apart from the record.

## Decision

1. **A scheme, DOC.** Each hand-written page under `docs/` is a document
   in `record/docs.d/`, its title the page's heading and its body the
   page. Its `path:` field is required and unique: it names the file the
   page is read at. Its status is `Active`; a page is retired by deleting
   it ([DP-017](../principles.d/DP-017.md)), so the scheme acknowledges that its status never varies.
2. **mantle writes the pages.** views.yaml binds `files.docs` as a
   `documents` binding over DOC. mantle writes each document to its
   `path:`, laid out as a composition rooted at itself, so a page can
   later name parts and queries like any passage. A page is generated and
   stamped like every other page mantle writes, and the DOC is what to
   edit.
3. **A link between pages is a citation.** The conversion retargets a link
   to another page at that page's DOC source, keeping its `#section`.
   mantle lands a reference to a written document on the written file,
   from every file it writes, so the page links the page, and the record
   can count what cites a page and refuse a link to one that is gone.
4. **luria knows which pages mantle writes.** It reads each DOC's `path:`
   through the binding, so the written pages are generated files: they are
   not scanned, and a citation in a page is counted once, at its DOC. A
   page stamped by `mantle publish` that no binding writes any more (a DOC
   whose `path:` moved, or that was deleted) is a violation, as a page
   stamped by `luria index` that luria no longer writes already is.
5. **The conversion is committed**: `scripts/docs_to_record.py`, as
   [Importing an existing corpus](../../docs/importing.md) recommends, so
   every judgement it made can be argued with.

## Alternatives

- **One views.yaml binding per page.** Every page would be a composition
  named twice: once as a passage, and once as a binding with its output.
  That is a hand-maintained projection of the docs tree ([DP-003](../principles.d/DP-003.md)), and a
  new page would need both. The `documents` binding lets the document say
  where it goes.
- **Keep `luria site` for the docs alone.** It would leave luria with a
  second renderer, Quartz and its pins, for one kind of page, against the
  ruling.
- **Let GitHub render `docs/`, with no site.** GitHub already renders
  markdown and relative links. But the site would stop being a docs site,
  and the docs would stay outside the record, where nothing can cite or
  count them.
- **Split each page into section passages now.** This would make each
  heading an addressable item. Nothing yet needs a section's address, a
  `[[DOC-NNN#section]]` link reaches one, and splitting a page later is
  an ordinary edit ([DP-014](../principles.d/DP-014.md)).

## Consequences

- The 30 pages are byte-identical below the stamp to what they were. The
  conversion surfaced a mantle bug along the way: a link whose label was a
  code span was never rebased (fixed in mantle's `documents` change).
- A contributor edits `record/docs.d/DOC-NNN.md`, not `docs/`. This is
  [Contributing: Documenting Luria](../../docs/contributing/documentation.md)
  section 7, and the stamp on every page says so.
- `luria new doc` scaffolds a DOC with a generic body and no `path:`. The
  lint refuses one without a `path:`, which names what is missing.
- The README is a DOC too: [DOC-031](../docs.d/DOC-031.md), written to `README.md`. A README opens
  on a logo and a badge, not a heading, so [DOC-031](../docs.d/DOC-031.md) sets `heading: false`.
  Its preface is [SEC-007](../passages.d/SEC-007.md), the logo and the `readme-badges` query, and its
  body carries its own `# Luria`. The badge is a query over the same
  `pending` table as the pending-decisions page, so it cannot disagree
  with that page. luria's README regions have no markers left in this
  README, so `luria index` writes nothing there. The region renderer stays
  for other records until its own removal.
- views.yaml `docs` gives mantle's site a Docs part, kept apart from the
  Record. The site opens on the docs map ([DOC-001](../docs.d/DOC-001.md)), a docs page reads as a
  page, and a link to a file the site does not publish opens on GitHub.
- Next: luria's and the init template's Pages switch to mantle, and
  `luria site` goes.
