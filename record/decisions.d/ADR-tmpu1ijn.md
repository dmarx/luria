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
# in `superseded_by: ADR-tmpu1ijn` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Proposed'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmpu1ijn:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'A record can name its own clingo programs, whose derived atoms are findings'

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
  A record may name `.lp` files of its own under `logic:`, each with the fact families it reads and the atoms it reports. luria grounds them beside its own programs, holds them to the same rule (stratified, exactly one answer set), refuses embedded scripts, and reports each named atom as a warning class gated and acknowledged like a pattern's. The fact families become a versioned interface. Rejected: an extension package per check, Python plugins in the repository, and arbitrary SQL.
---

# ADR-tmpu1ijn: A record can name its own clingo programs, whose derived atoms are findings

## Context

luria decides things about a record's graph in clingo programs over facts
the Python extracts ([ADR-127](ADR-127.md)): converse pairs, invariants, relations,
reliance and acknowledgements, each a `.lp` file in `luria/logic/` that
names the fact families it reads on a `% facts:` line. A record cannot add
one. Its own checks are reported patterns ([ADR-131](ADR-131.md)), coverage rules
([ADR-tmpaj4sm](ADR-tmpaj4sm.md)), or an extension: an installed Python package with an entry
point, made for checks that ask a third party.

A record that wants a check none of those can say, a count, a comparison
across documents, a rule that needs two negations, has to wait for luria to
grow a key for it, or write a package. Both are heavy for a rule of three
lines of Datalog, which the logic core already knows how to run.

## Decision

A record may name its own programs:

```yaml
logic:
  summaries_cover_accounts:
    program: logic/summaries.lp   # in the repository
    facts: [schema, documents]    # the families it reads
    report:                       # the atoms that are findings
      unsummarized/1: An account no current summary reads.
```

- **The same rule as luria's own programs.** Stratified Datalog, exactly one
  answer set; `derive` refuses any other count, naming the program.
- **No embedded scripts.** A program containing `#script` is refused at load,
  so a config cannot run arbitrary code ([DP-001](../principles.d/DP-001.md)).
- **Findings.** Each atom named under `report` is a warning class,
  `<program>.<predicate>`, its rows the atom's arguments, gated by
  `fail_on`, `baseline` and `mute`, and acknowledged by `pattern-ok:` in the
  document its first argument names.
- **The fact families are an interface.** They get a documented, versioned
  shape. A change to one is a release note, and a program naming a family
  luria no longer provides is refused at load rather than silently reading
  nothing.
- **Cost.** A program is grounded once per run with the families it names.
  `LURIA_TIMINGS=1` already prints how long each logic program took to
  solve; a record's own programs are timed and printed the same way.

## Alternatives considered

- **An extension package per check.** Right for a check that asks a third
  party; too heavy for a rule over the record's own facts.
- **Python plugins in the repository.** Arbitrary code, and a second way to
  read the graph beside the logic core ([DP-004](../principles.d/DP-004.md)).
- **SQL over an export.** The logic core is clingo ([ADR-127](ADR-127.md)); a second
  evaluator is a second definition of every fact.

## Consequences

- A record can check what it believes without a luria release.
- luria takes on an API: the fact families. That is the real cost, and why
  this is a decision of its own.
- If it proves not feasible, the built-in keys (reported patterns, coverage)
  stand on their own; nothing here depends on it.
