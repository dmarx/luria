---
status: Proposed
title: 'A source links by wikilink, and a markdown link target is written only when markdown is published'
version: 1
tags:
- references
- views
date: '2026-12-24'
summary: >-
  In a source, a reference is the bare code or the wikilink `[[CODE]]` /
  `[[CODE|label]]`, and nothing else. `luria link --fix` stops rewriting
  wikilinks into markdown links, and the lint stops asking a bare code to be
  one. Turning a reference into a link is the publisher's job, done for the
  surface it writes: a relative markdown path in a markdown file, a route
  on the web. The cost [ADR-025](ADR-025.md) named is accepted: a source read on GitHub
  shows brackets, not links. Rejected:
  - keeping link targets in sources, which need a rendering frame luria no
    longer has;
  - resolving targets from the source's own directory, which is wrong
    wherever the prose is transcluded.
influenced_by:
- ADR-005
- ADR-025
- ADR-055
---

# ADR-tmpxgw5d: A source links by wikilink, and a markdown link target is written only when markdown is published

## Context

A reference in a source is a markdown link today. `luria link --fix`
writes its target, and the lint fails a bare code ([ADR-005](ADR-005.md)). The target is
computed from where the prose *renders*, not where the file sits ([ADR-055](ADR-055.md)),
because a document scheme's fragments and a view's transclusions land in
other directories. [ADR-025](ADR-025.md) made wikilinks a way to request a link, and had
the fixer consume them, because GitHub shows `[[…]]` as literal brackets.

That frame only exists while luria renders ([ADR-tmpaq8zu](ADR-tmpaq8zu.md)). Once a
document's prose can appear in several publications, on a web route, in
a committed markdown file and inside a composed CLAUDE.md, no single target
is right for all of them. The owner, 2026-12-24: "luria links in ground
truth sources would be in the native `[[PREFIX-123]]` format, and then
converting those into markdown links is something we only do when we're
publishing markdown files."

## Decision

1. **A reference in a source is a code.** It is written bare (`ADR-013`)
   or as a wikilink (`[[ADR-013]]`, `[[ADR-013|the decision]]`), with
   [ADR-025](ADR-025.md)'s rules inside the brackets. A markdown link around a code is
   still read as a reference to that code. Its target is treated as
   decoration and is no longer checked.
2. **The fixer stops writing targets.** `luria link --fix` no longer
   turns codes into links. Its remaining jobs are typed references
   (`[[field::CODE]]` pushed into frontmatter) and anchors.
   `luria upgrade wikilinks` rewrites a record's existing code links back
   into wikilinks, keeping a label that differs from the code.
3. **The lint checks the code, not a link.** The "is not a link" finding is
   retired. Every check that asks about the referent stays: resolution,
   status, retirement, relations. `broken-targets` ([ADR-055](ADR-055.md)) narrows to
   links that are not codes, such as a path to a file or an external URL.
4. **A publisher resolves references for its surface.** mantle writes a
   relative path when it writes markdown, from the frame of the file it
   writes, and a route on the web. That is mantle's convention to record.
   luria's `export` provides what it needs: each reference's code, label,
   site and resolution.

## Alternatives considered

- **Keep link targets in sources.** They need a frame, and the frame is a
  publication's. One source rendered by two publications would need two
  targets.
- **Targets relative to the source file.** These are correct when the source
  is read in place, and wrong in every transclusion. That is the case
  [ADR-055](ADR-055.md) rejected it for.
- **Keep consuming wikilinks so that GitHub renders sources as links**
  ([ADR-025](ADR-025.md)'s reason). Sources are the authoring surface. The reading
  surface is mantle's site, and its committed markdown where a record wants
  that. A bracketed code is readable as text.

## Consequences

- Sources stop churning when a view moves. A move used to rewrite the
  link targets of every source rendered into it.
- Reading sources on GitHub shows `[[ADR-013]]` as text. A record that wants
  browsable markdown on GitHub publishes it through mantle.
- Supersedes [ADR-005](ADR-005.md)'s enforcement and [ADR-025](ADR-025.md)'s consumption once the
  upgrade ships. Narrows [ADR-055](ADR-055.md).
- `luria link --fix`'s rendering-frame code (`link_base`) goes with the
  views.
