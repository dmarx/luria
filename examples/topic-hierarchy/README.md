# Topic hierarchy

Topics that are documents, a hierarchy among them, and per-topic pages whose
shape the project decides.

- **Topics are TOPIC documents.** The `topics` vocabulary names TOPIC as its
  `source` (ADR-156): each document is one term, spelled by its `slug`, so
  notes tag by slug (`tags: [ecology]`) as with any vocabulary, and a new
  topic is a new document.
- **The hierarchy is a reference.** `broader` places a topic under one or
  more others (astronomy sits under both natural sciences and physics).
- **A topic's page is mantle's.** `views.yaml` binds NOTE's per-value pages
  (`note-tags`, a `value-page` over `NOTE.tags`) at
  `docs/notes/tags/<topic>.md`, and mantle writes one per topic (luria
  ADR-171). Without the binding there would be no topic pages and no links
  to them.

Until luria 3.0 this page was the record's own Jinja template, which also
listed a topic's subtopics and collapsed a long list behind its count.
luria no longer renders templates, and mantle's value page has neither
yet: the subtopics are the TOPIC document's inbound `broader` links, on its
own page.

```
LURIA_ROOT=$PWD luria lint
mantle publish --root .   # writes the index and the topic pages
```
