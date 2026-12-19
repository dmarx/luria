### Changed

- The built-in `retired-citations` class leaves core ([ADR-167](record/decisions.d/ADR-167.md)). A citation of a document that is not in force is reported only by a pattern the record declares. `luria upgrade retired-citations` declares it for an existing record: a `scanned` role, a `citable` group on each scheme's status field, and a `report: true` pattern named `retired-citations`, so `lint.fail_on`, `mute` and `baseline` entries naming the class keep working. Each `inactive-ok:` becomes `pattern-ok: retired-citations CODE` with its scope, expiry and reason. The upgrade prints how many (file, code) pairs the old check reported, so the pattern's count can be compared with it. Phase 5 of [#448](https://github.com/dmarx/luria/issues/448).
- `luria init`'s template declares the same check, and `--schemes` adds each new scheme to it.
- `luria lint --quick` no longer reports retired citations: a reported pattern runs in the full lint only.
- An `inactive-ok:` directive excuses nothing now and is reported under `stale-directives`, with the upgrade named as the fix. `luria ack` writes `unresolved-ok:` only, and names the `pattern-ok:` to write for a cited code.
- The README's second badge, "cited, not in force", is removed; the pending report's "Unack." column and the reference-status report's retired section go with it.

### Added

- A role may be `scanned: true`: every file the reference scan reads, in place of a list of `paths`.

### Fixed

- A citation excused by `mention-ok:` is no longer a `cites` edge, so a pattern over citations does not match a code the text only names.
