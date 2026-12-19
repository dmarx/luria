### Added

- `pattern-ok:` may name codes after the pattern name: `pattern-ok: inverted_premise CLAIM-001 — reason` answers only for the document's matches that hold CLAIM-001, as `inactive-ok: CLAIM-001` answers only for that code, so the next match at the same document is still a finding. A named code in no match is reported under `stale-directives`. Without codes the directive answers for every match at the document, as before. Phase 5 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Fixed

- A code named in a `pattern-ok:` directive is no longer read as a citation. A pattern over citations (`-[:CITES]->`) could otherwise match the directive's own mention of a code, and the acknowledgement would keep alive the match it answered for.
