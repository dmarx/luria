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
# in `superseded_by: ADR-tmp3l4j6` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Active'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmp3l4j6:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'What luria reports as missing, and where a record adds its own absence checks'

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
  A map, recorded so that a need phrased as 'report something missing' finds the checks that answer it. luria reports as missing: one side of a complete relation (`one-sided-relations`), a relation the body never explains or a citation with no stated relation (`unexplained-relations`, `unannotated-relations`), the two ends of an invariant relation not sharing a value (`unbound-relations`, `unbound-lines`), a scheme with no title or blurb (`undescribed-schemes`), a field, relation or value with no blurb (`undescribed-fields`), and a required field left empty, which the contract refuses. A record declares its own: a value of a vocabulary no document names (coverage rules), a shape a pattern can match (reported patterns), and anything else in a clingo program of its own. Each class keeps its own decision; this one decides nothing new.
---

# ADR-tmp3l4j6: What luria reports as missing, and where a record adds its own absence checks

## Context

On 2026-12-31 a request for "a luria warning when a line has no executive
summary" was first met with the claim that luria had no absence checks, and
then with proposals for new mechanisms. luria had several, each decided on
its own terms (relations, explanations, invariants, descriptions) and none
named as reporting something missing. A semantic search of this record for
"report a document that is missing" returned none of them in its top five.

## Decision

This decision records the family, so that a need phrased as absence finds
it. It changes no check.

**What luria reports as missing**, each a lint class with its own decision:

| missing | class | decided in |
|---|---|---|
| one side of a relation declared complete | `one-sided-relations` | [ADR-084](ADR-084.md), [ADR-137](ADR-137.md), [ADR-174](ADR-174.md) |
| an explanation in the body of a relation the field holds | `unexplained-relations` | [ADR-122](ADR-122.md), [ADR-123](ADR-123.md) |
| a stated relation for a citation whose field asks for one | `unannotated-relations` | [ADR-122](ADR-122.md) |
| a shared value between the two ends of an invariant relation | `unbound-relations`, `unbound-lines` | [ADR-120](ADR-120.md) |
| a title or blurb on a scheme | `undescribed-schemes` | [ADR-139](ADR-139.md) |
| a blurb on a field, relation or vocabulary value | `undescribed-fields` | [ADR-184](ADR-184.md) |
| a required field | a contract error, not a class | [ADR-060](ADR-060.md), [ADR-082](ADR-082.md) |

**What a record declares for itself:**

- **A value of a vocabulary that no document names:** a coverage rule
  ([ADR-183](ADR-183.md)).
- **A shape that should not occur**, including a path missing a step: a
  reported pattern ([ADR-131](ADR-131.md)).
- **Anything else stratified Datalog can say:** a clingo program of the
  record's own ([ADR-185](ADR-185.md)).

Each class is gated by `fail_on`, `baseline` and `mute`, and promoted to a
failure in config.

## Alternatives considered

- **A docs page only.** The needs index the owner is considering may
  generate one; a decision is where this record looks first, and is what the
  search ranks.
- **Rename the classes into one family.** Churn for every record, for a
  grouping a table gives.

## Consequences

- A new class that reports something missing adds a row here.
