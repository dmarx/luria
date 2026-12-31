---
# Don't copy this file by hand — run `luria new adr`, which assigns the
# identity and fills in the fields a machine can compute. WHICH identity
# depends on the scheme's `allocate` mode: `filing` (the default) takes the
# next free number on the spot, `merge` mints a temporary code that
# `luria concretize` numbers where merges serialize (ADR-049). The kinds are the
# config: every scheme, fragment directory and journal in luria.toml is one, so
# `luria new <kind>` works for a scheme the moment it is declared.
#
# Numbering is sequential and carries information (it's the order decisions were
# made). The filename is the code and nothing else; the title goes in `title:`
# below, where correcting it costs an edit rather than a rename plus every link
# (ADR-013).
#
# This frontmatter is the ONLY place these facts live. The index and the per-tag
# pages are generated from it (ADR-004) — never edit them by hand; mantle
# rebuilds them on the default branch.

# Active | Proposed | Deferred | Superseded | Rejected. Supersede when the
# CHOICE changes: set the old one to `status: Superseded`, name the successor
# in `superseded_by: ADR-tmperm7j` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Proposed'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmperm7j:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'A field, relation or vocabulary value with no blurb is reported'

# Which revision of this decision's claim you are reading. Standard frontmatter
# for every scheme, and it moves rarely here: a decision that CHANGES is
# superseded by a new one, not edited. Bump it when the same choice is restated
# more broadly — scope widened, wording generalized — and say what changed in a
# `history:` entry. Shown in the index only when it is not 1.
version: 1

# Browsing categories, pushed down onto the decision itself. One is normal; more
# than one is fine. A tag not listed in tags.yaml still works.
tags:
- record
- mechanism

date: '2026-12-31'

# Optional. The issue(s) this decision came from: '#123'.
issue: '#000'

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  `undescribed-schemes` is joined by `undescribed-fields`: a field, a plain field, a reference or a vocabulary value that declares no `blurb`. Off by default, as a disclosure; turned on with `lint.describe`, which names the kinds to check, and acknowledged in config with a reason, since what it names lives there. Rejected: folding it into `undescribed-schemes`, failing by default, and a report page with no lint class.
---

# ADR-tmperm7j: A field, relation or vocabulary value with no blurb is reported

## Context

`undescribed-schemes` reports a scheme that declares neither `title` nor
`blurb`, because the record description cannot say what such a scheme is
for. Nothing reports the same gap one level down. A field, a reference or a
vocabulary value with no `blurb` is invisible where it matters most: mantle
shows a note beside every name and value the record describes, so a missing
blurb is a hole a reader sees, and the record description lists the name
with nothing beside it.

## Decision

A warning class `undescribed-fields` reports, per scheme, each field, plain
field, reference and vocabulary value that declares no `blurb`.

- **Off by default.** It is a disclosure, not a guard ([DP-010](../principles.d/DP-010.md)): a record
  turns it on with `lint.describe: [fields, relations, values]`, naming the
  kinds it wants held, so a record can ask for relations first and values
  later.
- **Acknowledged in config,** since that is where the missing text would go:
  `describe_ok: {EXEC.short_label: internal, never shown}`. One that excuses
  nothing is reported stale.
- **A vocabulary's values are reported once,** where the vocabulary is
  declared, not once per scheme that uses it.

## Alternatives considered

- **Folding it into `undescribed-schemes`.** That class is about whether the
  record can describe its families at all; a record may well want one held
  and not the other.
- **On, or failing, by default.** Most records would get a wall of rows on
  upgrade; [DP-010](../principles.d/DP-010.md) puts disclosures behind an opt-in.
- **A report page only.** Nothing to gate, so nothing to hold a record to.

## Consequences

- nucleation and the anthology can find their missing blurbs and fill them,
  which mantle then shows as notes.
- A record that turns it on for values may face many rows at first; the
  `baseline` dial ([ADR-131](ADR-131.md)) is the way to hold the count and lower it.
