### Added

- `luria concretize --check --ref REF` says whether a commit still carries
  temporary codes, so you can ask before cutting a branch from it. It exits 1
  while any are waiting and 2 if the ref cannot be read, and it fetches
  nothing ([#325](https://github.com/dmarx/luria/issues/325)).
