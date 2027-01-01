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
# in `superseded_by: ADR-tmp65mwg` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: Proposed

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmp65mwg:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'Resolving titles takes five refusals in a row to stop asking a host'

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

date: '2027-01-01'

# Optional. The issue(s) this decision came from: '#123'.
issue: '#300'

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  arXiv sheds load by refusing about nine requests in ten at random, so a run
  of `luria-sources resolve` that stopped at the first refusal settled nothing
  nine times in ten. It now takes five in a row, pausing after each, while a
  refusal that says when to come back, and the lint, still stop at one.
  Rejected: twenty in a row, a wall-clock budget, and a setting.
influenced_by:
- ADR-096
- ADR-114
---

# ADR-tmp65mwg: Resolving titles takes five refusals in a row to stop asking a host

## Context

[ADR-096](ADR-096.md) ends a remote for the run at its first throttle, on the ground that
the second throttled identifier says nothing the first did not. [#300](https://github.com/dmarx/luria/issues/300) measured
the host it was written for. Of 30 requests to arXiv three seconds apart, 27
were refused and 3 answered, mixed together. [ADR-114](ADR-114.md) had already found the
refusals to be throttles; what was new is that they are close to random, so
one of them says little about the next request.

The effect was a queue of 332 identifiers ending after one request, in 751 ms,
with nothing settled.

## Decision

**`resolve` stops asking a remote after `PATIENCE` (5) refusals in a row.**
Any other answer starts the count again. It pauses `COURTESY` after a refusal
as it does after an answer, so a host is never asked faster than before.

**One refusal still ends it** in two cases. A refusal with `Retry-After` is an
instruction. And the lint asks with a patience of one, because a person is
waiting and it normally has one citation to check.

Simulated over the 332 identifiers at a pass rate of one in ten:

| refusals in a row | titles, mean | nothing settled | minutes, mean | a host that is down |
|---|---|---|---|---|
| 1 | 0.1 | 90% | 0.1 | 0 s |
| **5** | 0.7 | 59% | 0.3 | 12 s |
| 10 | 1.8 | 36% | 0.9 | 27 s |
| 20 | 7.3 | 12% | 3.7 | 57 s |
| 30 | 18.2 | 4% | 9.1 | 87 s |

Unsettled identifiers are asked first and answers are kept, so what one run
leaves the next one takes up.

At that rate five still settles nothing in more than half of runs. That is
accepted: a run stays under half a minute, and the next one tries again.

## Alternatives considered

- **Twenty or thirty.** Settle more per run, at four to nine minutes each. The
  owner judged twenty too many requests to a host that is refusing.
- **A wall-clock budget.** Bounds the cost directly, but spends all of it on a
  host that is down.
- **A setting.** Nobody has needed another value yet.

## Consequences

- `luria-sources resolve` against a host shedding load takes about 20
  seconds where it took one.
- The pass rate comes from one sample of 30 requests. A host much stingier
  than one in ten would almost always settle nothing.
- Not yet fired on arXiv itself; the tests use a stand-in that answers one
  request in ten.
