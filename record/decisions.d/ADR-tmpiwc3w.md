---
# Don't copy this file by hand — run `luria new adr`, which assigns the
# identity and fills in the fields a machine can compute. WHICH identity
# depends on the scheme's `allocate` mode: `merge` (the default) mints a
# temporary code that `luria concretize` numbers where merges serialize
# (ADR-049), `filing` takes the next free number on the spot. The kinds are the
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
# in `superseded_by: ADR-tmpiwc3w` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: Proposed

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmpiwc3w:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'The record names where it keeps copies of generated pages'

# Which revision of this decision's claim you are reading. Standard frontmatter
# for every scheme, and it moves rarely here: a decision that CHANGES is
# superseded by a new one, not edited. Bump it when the same choice is restated
# more broadly — scope widened, wording generalized — and say what changed in a
# `history:` entry. Shown in the index only when it is not 1.
version: 1

# Browsing categories, pushed down onto the decision itself. One is normal; more
# than one is fine. A tag not listed in tags.yaml still works.
tags:
- lint

date: '2027-01-01'

# Optional. The issue(s) this decision came from: '#123'.
issue: '#531'

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  `lint.stamps_exclude` lists globs whose stamped pages the lint does not
  report as left behind, for a copy of a generated page kept on purpose.
  Rejected: making the check one that roles bind, since a role may not name a
  generated page and this check looks for exactly those; and recognising a
  preview by a marker in the file.
influenced_by:
- ADR-171
- ADR-180
- ADR-182
---

# ADR-tmpiwc3w: The record names where it keeps copies of generated pages

## Context

A page stamped as written by `mantle publish` that no binding writes is a lint
violation ([ADR-171](ADR-171.md)). The check reads every markdown file in the repository.
A pull request that committed a disposable `burn/` folder of previews failed
on it, and the only way out was to strip the stamps from the copies ([#531](https://github.com/dmarx/luria/issues/531)).

## Decision

`lint.stamps_exclude` is a list of globs from the repository root. A stamped
page that one of them matches is not reported. It is empty by default.

## Alternatives considered

- **A check that roles bind**, as [ADR-182](ADR-182.md) has it for the text checks, and as
  [#531](https://github.com/dmarx/luria/issues/531) proposed. [ADR-182](ADR-182.md) also refuses a role whose paths match a generated
  page, because a role is how luria would start to read one ([ADR-180](ADR-180.md)). This
  check exists to find generated pages no one accounts for, so the role it
  needs is the one that is refused. A role naming only known folders would
  miss the pages that matter.
- **A marker in the file** saying it is a preview. Every tool that writes one
  would have to add it, and a stale page could carry it too.

## Consequences

- [ADR-182](ADR-182.md)'s rule holds for checks of what a file says. This one asks whether
  the file should exist, and stays a check of the whole repository.
- A glob that matches nothing is not reported: a preview folder comes and
  goes, and the setting should outlive it.
