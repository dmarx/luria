### Changed

- The identifier check, which asks whether an `arxiv:` or `doi:` names the paper its document claims, is no longer part of core. It ships as `luria-sources` in `extensions/luria-sources`, and a record turns it on under `extensions.sources` in `luria.yaml` ([ADR-tmplgpbp](record/decisions.d/ADR-tmplgpbp.md)). Core lint no longer reaches the network.
  - **Breaking:** luria refuses to load `lint.network` and a remote's `title_re`, and names their new homes: `extensions.sources.network`, and `extensions.sources.titles.<REMOTE>.pattern` beside `url`, which replaces `uris.title`.
  - `luria remotes --resolve` is now `luria-sources resolve`. The old flag prints where it went.
  - The generate action's `resolve` input installs the extension from the action's own checkout (override with the new `sources-pip-spec` input) and runs `luria-sources resolve`.
  - `luria-sources` is not on PyPI yet; install it from `extensions/luria-sources`.

### Added

- `extensions:` in `luria.yaml`, for components a record opts into. Core loads each by entry point (group `luria.extensions`), and the classes it reports are reported, failed, baselined and muted like core's. A record that names an extension nobody installed fails the lint.
