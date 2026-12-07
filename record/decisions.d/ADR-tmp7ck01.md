---
status: 'Proposed'
title: "A site page counts the backlinks a value's page lists, and links to it"
version: 1
tags:
- docs
date: '2026-12-07'
summary: >-
  An inbound edge through a field the citing scheme groups by is shown on the target's site page as one count per citing scheme, linked to that scheme's page for the value, which a project may render with its own template ([ADR-147](ADR-147.md)). Other relations are listed as before. Rejected: a size threshold in the site code, leaving the full list, and templating the site page itself for now.
influenced_by:
- ADR-147
---

# ADR-tmp7ck01: A site page counts the backlinks a value's page lists, and links to it

## Context

A document's site page shows its typed edges both ways (`site_page._edges`):
every document that names it, one link each. For most relations that is
the point. A field the citing scheme groups by is different. Each of its
values already has a page, at `<view>/<field>/<value>.md`, that lists the
same documents. Since [ADR-147](ADR-147.md)'s migration, a project can also decide that
page's shape, collapsing a long list behind its count.

The site page lists them all the same, in Python, with no way for a
project to change it. The pressure is tags. Once a sourced vocabulary's
values are edges (`ADR-tmpiakau` on its own branch), nucleation's ecology
topic carries 196 backlinks. Grouped references (`group: true`) already
have the problem on main.

## Decision

- **An inbound edge through a field its source scheme groups by is
  counted, not listed.** The page shows one item per citing scheme, such
  as "26 CLAIM documents", linked to that scheme's page for this value.
  The view decides what the page shows.
- **Which page is the value's own.** For a grouped reference, the page is
  named for the target's code. For a sourced vocabulary, it is the term
  the target document is.
- **Every other relation is listed as before**, one link per document.

## Alternatives rejected

- **A size threshold in the site code.** Past N it would collapse to a
  count. But the threshold would be a Python constant, or one more config
  key for a page the project already controls through its template. Every
  site page would then carry a second, weaker copy of the view's decision.
- **Leaving the list.** A busy term's page becomes thousands of links that
  no view governs and no project can shape.
- **Rendering the site page from a template too** ([ADR-147](ADR-147.md)'s
  `scheme-document`). That may come, and [ADR-148](ADR-148.md) plans to retire this
  Quartz-specific code. Until then, deferring to the page that is already
  a view is the smaller step.

## Consequences

A reader of a term's site page reaches its members in one more click,
through a page whose shape the project chose. A field the citing scheme
does not group by is unaffected.
