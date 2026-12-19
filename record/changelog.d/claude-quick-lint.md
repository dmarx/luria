### Added

- `luria lint --quick` runs the checks that read one document at a time and skips view rendering and the status warnings, for a check on every push; the full lint stays the default and gates the merge ([ADR-tmphxsth](record/decisions.d/ADR-tmphxsth.md)). Its verdict names what it did not check, so a quick pass never reads as a full one. The lint action takes `quick: "true"`. On nucleation a warm quick lint takes 25 s, against 116 s for the full one.
