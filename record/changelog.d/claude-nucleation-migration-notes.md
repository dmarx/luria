### Added

- A how-to, [Move a record onto declared status meanings](docs/how-to/declared-meanings.md): the two upgrades in order, what each writes, what to narrow afterwards, and what to prune, with nucleation's measured numbers as the worked example. [ADR-167](record/decisions.d/ADR-167.md).

### Fixed

- `luria upgrade retired-premises` refuses to run while `inactive-ok` directives remain, and says to run `luria upgrade retired-citations` first. Run first, it carried none of the dated acknowledgements, which were still `inactive-ok`. The citation upgrade would then have rewritten them for its own pattern only. On nucleation that order reported 50 rows instead of 36.
