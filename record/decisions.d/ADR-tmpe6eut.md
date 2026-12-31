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
# in `superseded_by: ADR-tmpe6eut` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Active'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmpe6eut:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'luria reports where a run spends its time when asked, with LURIA_TIMINGS'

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
- architecture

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
  Setting `LURIA_TIMINGS=1` makes any luria command print one line per timed phase to stderr: the facts read, each logic program solved, a record's own programs, and the command as a whole, as wall-clock time and the CPU time of the thread that ran it. Unset, a timed block costs one environment lookup and prints nothing, so the markers stay in the code. Use it before saying a command is slow, or that a change made it slower. Recorded after the fact: the mechanism dates from the logic-core migration, and was found only by reading the code. Rejected: a profiler run on demand, and timing written to a file.
---

# ADR-tmpe6eut: luria reports where a run spends its time when asked, with LURIA_TIMINGS

## Context

`luria/timing.py` has timed luria's phases since the logic-core migration
([ADR-127](ADR-127.md)), whose kill criterion on speed needed a number. It is switched on
by an environment variable, documented in the configuration reference's
table of variables, and mentioned in passing by [ADR-146](ADR-146.md) and [ADR-185](ADR-185.md). No
decision says what it is for. On 2026-12-31 a draft decision claimed
nothing timed luria's logic programs, and a semantic search of this record
for "time how long each logic program takes" did not find it: a feature is
found by need only where some document says, in a need's words, what it
lets someone do.

## Decision

`LURIA_TIMINGS=1` makes any luria command print, to stderr, one line per
timed phase as it finishes:

```
luria: timing: facts schema+documents 0.487s, cpu 0.247s (10238 facts)
luria: timing: solve relations 3.918s, cpu 0.188s
luria: timing: command lint 54.987s, cpu 29.261s
```

- **Wall-clock first, then CPU** of the thread that ran the phase. A wide gap
  is waiting (the render pool holding the interpreter), not work.
- **What is timed:** reading each set of fact families, solving each of
  luria's logic programs and each of a record's own ([ADR-185](ADR-185.md)), and the
  command as a whole.
- **Unset, it costs one environment lookup** and prints nothing, so the
  markers stay in the code for good.
- **Use it before saying a command is slow,** or that a change made it
  slower.

## Alternatives considered

- **A profiler run on demand.** It answers "which function", not "which
  phase", and its overhead distorts the number a kill criterion needs.
- **Timing written to a file.** A second artifact to find; stderr sits
  beside the output it explains.
- **Status quo, no decision.** The feature works, but a need phrased as a
  question about speed does not find it.

## Consequences

- A slow-run report starts from numbers per phase.
- New timed phases use `timing.timed(label)`, and this decision lists what is
  timed; a new phase worth naming is a revision here.
