# Topic hierarchy

Topics that are documents, a hierarchy among them, and per-topic pages whose
shape the project decides.

- **Topics are TOPIC documents.** The `topics` vocabulary names TOPIC as its
  `source` (ADR-156): each document is one term, spelled by its `slug`, so
  notes tag by slug (`tags: [ecology]`) as with any vocabulary, and a new
  topic is a new document.
- **The hierarchy is a reference.** `broader` places a topic under one or
  more others (astronomy sits under both natural sciences and physics).
- **A topic's page exists because a view renders it.** The view
  `note-tags` (`each: NOTE.tags`) renders NOTE's per-value pages
  (`docs/notes/tags/<topic>.md`) from `record/views.d/topic.md.j2`, in
  place of luria's `luria:scheme-value.md.j2` (ADR-147). Without the view
  there would be no topic pages and no links to them. The template gets the
  page's context and every view's function, and reads the term's own
  document (`doc(target)`) for its subtopics (`inbound(..., "broader")`).

The template decides when to list and when to collapse. A topic with up to
five notes lists them; one with more collapses them behind their count, as
ecology's six do. A topic with up to two subtopics lists them; natural
sciences, with three, collapses them.

```
LURIA_ROOT=$PWD luria index
LURIA_ROOT=$PWD luria lint
```
