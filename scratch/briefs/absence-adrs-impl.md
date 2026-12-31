# Brief: implement the three decisions of dmarx/luria#530

Delegated work, persisted in the repository as it goes. luria keeps no
brief directory of its own, so this one starts `scratch/briefs/`.

Implement the three Proposed decisions merged in dmarx/luria#530 (coverage
rules, a record's own clingo programs, undescribed fields), now numbered
ADR-183, ADR-185 and ADR-184.

## Process

- Three pull requests into `main`, one per decision, in this order, each cut
  from current `origin/main`:
  1. `claude/exciting-hamilton-y9uhqv--undescribed-fields` (ADR-184)
  2. `claude/exciting-hamilton-y9uhqv--coverage-rules` (ADR-183)
  3. `claude/exciting-hamilton-y9uhqv--local-logic` (ADR-185)
- This brief is the first commit on the first branch. Push after every step.
- TDD: failing tests first, then the code. `luria lint` clean. A changelog
  fragment per PR. Configuration reference prose goes in its sources (the
  dataclass docstrings and `record/passages.d/`), never the generated page.
  A decision implemented is set Active in its PR (version bump, history).
- Fire each new guard once on a real case (nucleation, in a scratch
  worktree, never committed to), and say so in a devlog entry. Expected:
  the coverage rule "Active line with no Current EXEC" reports exactly
  inherited-trauma, hyperbolic-codes, harmful-species; undescribed-fields
  reports its counts per kind.
- Pull requests are opened, not merged.

## Guidance

- Implement each decision as its ADR states; where one is wrong or
  unimplementable as written, revise it in the same PR and say so.
- ADR-185 (fact families as a versioned interface, `#script` refused, one
  answer set) may need scoping down: implement a minimal safe version and
  state exactly what is deferred.
- Before inventing a mechanism, search luria for an existing one, and
  report what was reused.
