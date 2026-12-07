### Added

- A vocabulary can read its terms from a scheme's documents: `vocabularies.<name>.source: TOPIC`, or `{scheme: TOPIC, key: slug, label: title, blurb: summary}` to name the fields read. Entries keep tagging by bare slug; each document is one term, a document under a temporary code included, and every reader of the vocabulary (closed fields, `each:`, `axis`, templates) sees the terms as before, each with its `code`. A document without the key, or two spelling one key, is refused at load ([ADR-tmp12vom](record/decisions.d/ADR-tmp12vom.md)).
- `promote_vocabulary` takes `keep_values: true`: it files one document per term and points the vocabulary at them, rewriting no entry, field or view.
