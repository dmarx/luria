### Changed

- luria's CI and the `luria init` docs workflow pin mantle's `publish`
  action to a commit on mantle's main (`83f4b5f8`). The old pin named a
  copy of the same change on a session branch, which would stop resolving
  once that branch is deleted. The code the action runs is identical.
