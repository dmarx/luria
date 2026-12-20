### Added

- A published release collects the changelog under its version. `luria
  collect --version TAG --at TAG` writes a `## TAG — <date>` section from
  the fragments the tag's tree holds, even when only stubs were filed, and
  does not collect a version twice. `--date` dates it by the release
  ([ADR-tmp4ezi1](record/decisions.d/ADR-tmp4ezi1.md), [#464](https://github.com/dmarx/luria/issues/464)).
- `luria release-notes TAG` prints a version's changelog section with its
  links absolute against the tag's tree, and with `--body FILE` splices it
  into a release body above the forge's own list.
- The CI workflow, and the `docs.yml` that `luria init` scaffolds, run a
  `release-notes` job on a published release: collect, commit, and lead
  the release's notes with the section.

### Changed

- In the `changelog` style, every fragment's `### Breaking` section is
  lifted into one `### Breaking` that opens the batch. The fragment
  template has the heading and says what goes under it.

### Documentation

- `CHANGELOG.md` has sections for 2.1.0 and 2.2.0, with their breaking
  changes and the how-tos that move a record across them. The docs index
  has an "Upgrading luria" section.
