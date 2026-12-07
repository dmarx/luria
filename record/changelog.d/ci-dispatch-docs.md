### Changed

- CI started by hand (`workflow_dispatch`) takes two inputs ([ADR-155](record/decisions.d/ADR-155.md)):
  `docs`, on by default, regenerates and lints the default branch as a push
  does, and `collect`, off by default, runs the changelog collection. The
  docs workflow `luria init` scaffolds has the same shape. A manual run
  started without inputs no longer collects.
