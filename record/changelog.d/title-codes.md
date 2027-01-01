### Breaking

- `luria lint` fails a scheme document whose `title:` cites a code, this
  project's or a remote's. Reword the title and its heading, or put the code in
  backticks if it is only mentioned; cite it in the body or a reference field.
  Journal titles are not checked ([ADR-tmply5ui](record/decisions.d/ADR-tmply5ui.md), [#393](https://github.com/dmarx/luria/issues/393)).

### Fixed

- The repair no longer links a code in the heading that copies `title:`, which
  made the two disagree and failed the next lint ([#393](https://github.com/dmarx/luria/issues/393)).

### Changed

- `luria new` accepts an issue number in a title, which it refused along with
  codes.
