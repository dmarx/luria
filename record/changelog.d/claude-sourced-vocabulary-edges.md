### Added

- A field drawing from a sourced vocabulary is a typed relation to the documents its values spell ([ADR-tmpiakau](record/decisions.d/ADR-tmpiakau.md)). `tags: [endosymbiosis]` is an edge `tags` to the TOPIC whose slug it is, in the graph, the logic core's facts and the config's pattern checks, so a pattern can hop over it: `(c:CLAIM)-[:tags]->(t:TOPIC)-[:broader*]->(p:TOPIC)` reaches every ancestor of a claim's tags while the claim carries only its own. The value on disk stays a slug; a value no document spells is no edge.
