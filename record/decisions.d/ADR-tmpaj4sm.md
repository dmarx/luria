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
# in `superseded_by: ADR-tmpaj4sm` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Proposed'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmpaj4sm:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'A record can declare that every value of a vocabulary is covered by a document'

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
  A top-level `coverage:` table names rules of one shape: every value of a vocabulary, optionally only those whose source document is in a status group, must be named in a field by some document of a scheme, optionally in a status group. Each rule is a warning class named after it, lowered to one stratified clingo rule over facts the logic core already extracts, gated by `fail_on`, `baseline` and `mute`, and acknowledged by `coverage-ok:` in the value's source document. Rejected: writing the absence as a reported pattern with `WHERE NOT`, a `required` flag read backwards, and a Python check.
---

# ADR-tmpaj4sm: A record can declare that every value of a vocabulary is covered by a document

## Context

A record's vocabularies often promise a document per value that nothing
checks. In nucleation every line of inquiry is meant to have a current
executive summary (EXEC), and every work a manuscript; on 2026-12-31 three
Active lines had neither, and four works had no manuscript, and nothing
said so. The shape is always the same: a value exists, and no document of
some scheme names it.

luria can already report shapes the record should not contain, as patterns
declared `report: true` ([ADR-131](ADR-131.md)). Those match paths that are there.
Absence can be written as one, a node followed by `WHERE NOT` and a path,
but only where the vocabulary is sourced from documents ([ADR-156](ADR-156.md)), since a
pattern's first node is a document; a vocabulary declared in config has no
document to start from. And the reader has to recognise a coverage rule
from a negated path, where the record means "every value has one".

The facts it needs are already extracted: a value's source document and
its status, and every document's field values, which for a sourced
vocabulary are `ref_value` facts (`luria/facts.py`).

## Decision

A top-level `coverage:` table names rules:

```yaml
coverage:
  line_without_summary:
    values: lines                 # the vocabulary
    where: {status: [Active]}     # optional: the value's source document's status
    named_by:
      scheme: EXEC
      field: line
      status: [Current]           # optional; a group name is accepted, as in a pattern
    blurb: An Active line with no current executive summary.
```

- **Each rule is a warning class** named after it, reported by `luria lint`
  and gated by `fail_on`, `baseline` and `mute` like a reported pattern.
  A row names the value, and its source document where it has one.
- **It is lowered to clingo,** one stratified rule over the logic core's
  facts:
  `uncovered(V) :- value_of(lines, V, D), status(D, "Active"), not covered(V).`
  with `covered(V) :- ref_value(E, line, V), doc(E, "EXEC"), status(E, "Current").`
  Negation as failure over ground facts costs one pass.
- **An acknowledgement** is `coverage-ok: line_without_summary — reason` in
  the value's source document. A value with no source document is
  acknowledged by `mute` or `baseline` only, since there is nowhere else to
  write it.
- **Checked at load:** the vocabulary, scheme and field must exist, the field
  must draw from that vocabulary, and a status or group must be one the
  scheme declares ([DP-001](../principles.d/DP-001.md)).

## Alternatives considered

- **A reported pattern with `WHERE NOT`.** It reaches only sourced
  vocabularies, hides the intent in a negated path, and has no natural place
  for an acknowledgement when the value's document is the absent one's
  subject rather than the match's first node.
- **A `required` flag read backwards** (a field declared "every value must be
  used"). It ties the rule to one field, and cannot say which documents
  count, by scheme or status.
- **A Python check per case.** One release per new shape, which is what
  [ADR-131](ADR-131.md) removed for patterns.

## Consequences

- nucleation can declare line-without-summary and work-without-manuscript as
  configuration, with no release.
- The rule generalises one level: it says a value is covered, not how many
  times, or by whom besides scheme and status. Richer coverage is a record's
  own clingo program ([ADR-tmpu1ijn](ADR-tmpu1ijn.md)).
