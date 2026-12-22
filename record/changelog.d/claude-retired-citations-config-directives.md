### Fixed

- `luria upgrade retired-citations` no longer loses its own config write
  when `luria.yaml` is a scanned file holding `inactive-ok` directives. It
  rewrote those directives from the text on disk and wrote the result after
  the new config, so the `scanned` role, the `citable` groups and the
  pattern were gone while it printed "wrote luria.yaml". The config's
  directives are now rewritten first, and the config's edits are made on
  that text. A second run of 2.2.0's upgrade worked around it. Found
  upgrading dmarx/anthology-of-the-sota, whose config held four.
