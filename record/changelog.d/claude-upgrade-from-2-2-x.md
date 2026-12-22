### Changed

- The upgrades 3.0 deleted run from luria's `2.2.x` branch, not from a
  PyPI release. The branch is 2.2.0 plus the `retired-citations` fix that
  keeps its own config write. PyPI's 2.2.2 was built from `main` and has
  none of these upgrades. The refusal message, `docs/cli.md` and the
  declared-meanings how-to give the install line:
  `pip install 'luria @ git+https://github.com/dmarx/luria@2.2.x'`.
