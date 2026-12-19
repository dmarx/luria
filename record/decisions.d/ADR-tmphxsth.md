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
# pages are generated from it (ADR-004) — never edit them by hand; run
# `luria index`.

# Active | Proposed | Deferred | Superseded | Rejected. Supersede when the
# CHOICE changes: set the old one to `status: Superseded`, name the successor
# in `superseded_by: ADR-tmphxsth` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Proposed'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmphxsth:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'A quick lint runs on every commit; the full lint gates the merge'

# Which revision of this decision's claim you are reading. Standard frontmatter
# for every scheme, and it moves rarely here: a decision that CHANGES is
# superseded by a new one, not edited. Bump it when the same choice is restated
# more broadly — scope widened, wording generalized — and say what changed in a
# `history:` entry. Shown in the index only when it is not 1.
version: 1

# Browsing categories, pushed down onto the decision itself. One is normal; more
# than one is fine. A tag not listed in tags.yaml still works.
tags:
- mechanism
- ci

date: '2026-12-19'

# Optional. The issue(s) this decision came from: '#123'.

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  Proposed. `luria lint --quick` runs the checks that read one document at a time and skips the two whole-corpus stages, view rendering and the status sections: 25 s instead of 116 s warm on nucleation. The full lint stays the default and gates the merge, and a quick pass names what it did not check. The workflow says which runs when; the record gains no key. Rejected: incremental lint by commit. Deferred: incremental by radius, which could bring the lookup classes back to the quick run.
influenced_by:
- ADR-162
- ADR-163
---

# ADR-tmphxsth: A quick lint runs on every commit; the full lint gates the merge

## Context

A full `luria lint` on nucleation's 14,000 documents takes 116 s warm, after the fact cache ([ADR-162](ADR-162.md)) and the read pass ([ADR-163](ADR-163.md)). Of that, 91 s is two stages that read the whole corpus. Rendering every view and report takes 51 s, and 36 s of that is the reference scan inside the reports. The status sections take 40 s, spread over a dozen classes. The checks that read one document at a time (frontmatter, form text, contracts, numbers, aliases, unique fields, journals, version history, bare codes, wikilinks) take about 25 s together.

That is a long wait on every commit for a contributor who changed one file. Most of a full lint's answer cannot change between two commits that touched different documents, and the part that can is the part a merge must not skip.

## Decision

**`luria lint --quick` runs the checks that read one document at a time, and skips the two whole-corpus stages:** view rendering and the status sections. The full lint stays the default ([DP-010](../principles.d/DP-010.md): a guard opts out, so the cheap mode is the one asked for by name). It is the run that gates a merge.

**A quick pass says what it did not check.** Its verdict is `quick lint clean — not checked: …. Run luria lint before merging.`, never `docs lint clean`. A quick pass that read like a full one would be an absence that reads exactly like a success ([DP-015](../principles.d/DP-015.md)).

**When each runs is the workflow's choice, not the record's** ([DP-019](../principles.d/DP-019.md)). The lint action takes `quick: "true"`. The recommended shape is quick on every push and full on the pull request check that gates the merge. `luria.yaml` gains no key for it.

The quick set is a subset of the full lint, not an approximation of it: every check it runs, it runs whole. So a quick finding is always a real one, and a quick pass promises nothing about what it skipped.

Measured on nucleation, warm: quick 25 s, full 116 s.

## Alternatives

- **Incremental by commit**: lint only the files changed since the last linted commit, with that commit kept as state. Rejected. It needs a clean tree and a state file that rebases, resets and branch switches invalidate, and a changed `luria.yaml` or luria version changes every file's answer without changing any file. The fact cache already makes the per-document checks incremental, keyed by content, with none of that bookkeeping.
- **Incremental by radius**: rerun a whole-corpus check only for what a change can reach. For lookups (a code resolves; a citation names a retired document; a directive excuses a site), that is the sites in changed files plus the sites citing changed documents. For transitive graph rules, it is what the change connects to. Not rejected, deferred: it is how the quick set could take back the most useful status classes (`unresolved-codes` above all) at the cost of tracking dependencies. Its risk is a missed dependency giving a stale clean, so it needs a test that compares incremental and full answers after random edits. The radius sizes on nucleation are not yet measured.
- **A configured set of classes for the quick run.** Rejected for now. It would put "when" into the record's configuration, and every class it names would cost the full scan anyway, which is most of the time saved.

## Consequences

- A contributor who runs only `--quick` before pushing learns about a retired citation, an unresolved code or any `fail_on` class at the pull request, not at the commit.
- The quick set is defined in one place, `lint._findings(quick)`, and named in `lint.QUICK_SKIPS`, which the verdict prints. A new check that reads the whole corpus belongs on the full side.
- `tests/test_quick_lint.py` pins that a quick run calls neither whole-corpus stage, that its verdict names what it skipped, that it still fails a per-document violation, and that the full lint is the default.
