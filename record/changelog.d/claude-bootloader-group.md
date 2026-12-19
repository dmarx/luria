### Changed

- This record's bootloader view lists the principles in an `in_force` group that DP's status field declares, through `docs('DP', group={'status': 'in_force'})`, instead of `in_force=true`, which reads the scheme's built-in `active` word. The output is unchanged. `in_force=` keeps working until the `active` key goes. This is the first consumer moved in phase 3 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-tmp2q8cm](record/decisions.d/ADR-tmp2q8cm.md)).
