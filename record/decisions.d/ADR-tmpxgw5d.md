---
status: Proposed
title: 'A reference in a source may be a markdown link or a wikilink; the record names its preferred form, and luria link converts in the direction asked'
version: 1
tags:
- references
- views
date: '2026-12-24'
summary: >-
  A reference to record content may be written three ways:
  - as a markdown link around a code (today's form);
  - as a wikilink `[[CODE]]` / `[[CODE|label]]`;
  - as a bare code.

  The record names its preferred form in `links.form`, which defaults to
  `markdown`, so every current record is compliant unchanged. The lint
  reports a reference in another form, and the conversion that fixes it is
  named by its direction: `luria link --to markdown` or `--to wikilink`.
  `--fix` is kept as a deprecated alias for `--to` the preferred form.
  Converting to wikilinks covers only links to record content, a remote's
  included, and leaves every other link alone. A markdown target in a
  source is relative to the source file; a publisher rebases it when
  transcluding. Relation shorthand and anchor repair move to `luria
  repair`. Rejected:
  - wikilinks only, which would force every record to be repaired;
  - markdown only, [ADR-025](ADR-025.md)'s consumption;
  - an undirected `--fix`.
influenced_by:
- ADR-005
- ADR-025
- ADR-055
---

# ADR-tmpxgw5d: A reference in a source may be a markdown link or a wikilink; the record names its preferred form, and luria link converts in the direction asked

## Context

A reference in a source is a markdown link today, and the lint fails a
bare code ([ADR-005](ADR-005.md)). `luria link --fix` writes each target, computed from
where the prose *renders*, not where the file sits ([ADR-055](ADR-055.md)). Wikilinks are
a way to request a link, and the fixer consumes them ([ADR-025](ADR-025.md)), because
GitHub shows `[[…]]` as literal brackets.

Under [ADR-tmpaq8zu](ADR-tmpaq8zu.md) luria renders nothing, so it has no rendering frame
left to compute a target from. A document's prose can appear in several
publications, and no single target fits all of them. An earlier draft of
this decision made wikilinks the only form. The owner, 2026-12-24, kept
both:

> we still accept markdown links, so all current records are already
> compatible without having to be repaired, but luria no longer rejects
> wikilinks. We keep the ability to write link targets as markdown, but we
> also add a commandline ability to go in the other direction. this way,
> luria can own the ground truth data and own some limited capabilities for
> standardizing how the ground truth data is represented. […] we should
> probably change the behaviors name from --fix to instead specifying which
> direction we're pushing the representations

luria already standardizes how its sources represent facts, for example by
writing the converse of a declared relation. The form a reference takes
is the same kind of standardization.

## Decision

1. **Three forms are references.** Each of these names record content:
   - a markdown link whose target resolves to a code: `[ADR-013](ADR-013.md)`,
     or `[the decision](ADR-013.md)`;
   - a wikilink, with [ADR-025](ADR-025.md)'s rules inside the brackets: `[[ADR-013]]`,
     `[[ADR-013|the decision]]`, `[[ADR-013#section]]`;
   - a bare code: `ADR-013`.

   Every check that asks about the referent applies to all three alike:
   resolution, status, retirement and relations.
2. **The record names its preferred form.** `links.form` is either
   `markdown`, the default, or `wikilink`. The lint reports a reference to
   record content written in any other form. The finding replaces "is not a
   link" ([ADR-005](ADR-005.md)), and it says the form found, the form wanted, and the
   command that converts. A record that sets nothing lints as it does today.
3. **`luria link` converts in a named direction.**
   - `--to markdown` writes each wikilink and bare code as a markdown link.
     A label is kept, and `#section` becomes the target's fragment.
   - `--to wikilink` writes each markdown link to record content as a
     wikilink. It writes `[[CODE]]` when the label is the code, and
     `[[CODE|label]]` when it isn't. A target's fragment becomes `#section`.
   - "Record content" includes a remote's codes. A remote's URL template is
     how luria writes `LU-ADR-013` as a URL, so luria can read such a URL
     back as `[[LU-ADR-013]]`. A link to anything else, such as an
     arbitrary URL or a path to a file that is not a document, is left as
     written.
   - `--fix` stays as a deprecated alias for `--to` the record's preferred
     form, and it says so when used.
4. **A markdown target in a source is relative to the source file.** This
   holds for this record's codes. A remote's code is linked by its absolute
   URL, as it is today. A publisher writes its own targets for the surface
   it writes, and rebases a source's relative target when it transcludes the
   prose ([MA-ADR-025](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-025.md)). That is the frame a reader of the source in place
   uses, and the only one luria still knows. [ADR-055](ADR-055.md)'s rendering frame ends
   with luria's views. A record whose prose renders into another file, such
   as fragments rendered into a document, converts its targets once: `--to
   wikilink`, then `--to markdown`.
5. **`luria link` is only about how a reference is written.** Its other
   current jobs move to `luria repair`, which already writes what a source
   can derive:
   - moving `[[field::CODE]]` shorthand into frontmatter;
   - repairing anchors.

   `broken-targets` ([ADR-055](ADR-055.md)) narrows to links that are not record content,
   because a reference to record content is checked as a code in every
   form.

## Alternatives considered

- **Wikilinks only** (this decision's first draft). It would force every
  existing record to be repaired, and it would make sources read worse on
  GitHub for records that never publish elsewhere.
- **Markdown only, with wikilinks consumed** ([ADR-025](ADR-025.md)). It ties every source
  to a link target, and a target needs a frame that luria no longer has.
- **Keep an undirected `--fix`.** Once two forms are valid, a command
  that does not say which way it goes cannot tell the user what it is about
  to rewrite.

## Consequences

- No record has to change. A record that wants wikilinks sets `links.form:
  wikilink` and runs `luria link --to wikilink` once.
- The finding and its remedy name both forms, so a record that set its form
  deliberately is never told to undo it.
- mantle reads all three forms when it publishes ([MA-ADR-025](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-025.md)). `export`
  carries each reference's code, label, fragment and site, whichever form
  the source used.
- Supersedes, once it ships: [ADR-005](ADR-005.md)'s demand that references be links,
  [ADR-025](ADR-025.md)'s consumption of wikilinks, and [ADR-055](ADR-055.md)'s rendering frame for
  record content.
