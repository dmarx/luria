# luria/vocabularies.py
"""A frontmatter field backed by a controlled vocabulary.

    vocabularies:
      worlds:
        A: {label: The unbroken line, blurb: where the treaty holds}
        B: {label: The main line}

    schemes:
      SCENE:
        axis: tags                   # the field that heads the index
        fields:
          worlds: {vocabulary: worlds, many: true, default: [B]}
          tags:   {vocabulary: topics, many: true, closed: false}

A scheme directory used to hold two of these as hand-built special cases —
`statuses.yaml` behind `status:` (closed, one value) and `tags.yaml` behind
`tags:` (open, many). A downstream record's `worlds: [A, C]` on 37 of 75
entries, from a closed six-value set, was the third and showed the pattern
(ADR-076). `status` came in under it at #181; `tags` came in last
(ADR-098), once a vocabulary could be OPEN and a group could name the
field it constrains.

The vocabulary is the values; the `fields` table is the wiring, and the
wiring is explicit. Closed is the default: a value the vocabulary does not
declare is a finding. Open is what `tags` needed — the declaration supplies
order, label and blurb for the values a project has an opinion about, and
reaching for a new one stays an edit to a document. A default is an
*effective* value — every consumer reads an absent field as it — and never
a rewrite of the source.

The pages a field's values head — an index's blocks, a page per value —
are mantle's publication's (luria ADR-171); this module keeps what a
vocabulary *is*: its declared values, and how a value is labelled.

The contract compiles the field (`contract.for_scheme`) and the lint checks
it; the config validates the declaration at load, eagerly, like a group.
"""

from __future__ import annotations




def declared(values: dict | None) -> dict[str, dict]:
    """`{value: {label, blurb}}` in declaration order, or `{}` when a scheme
    names no vocabulary.

    Takes the values rather than a path since ADR-098: a vocabulary is
    declared once under `vocabularies:` and referenced by name, so there is no
    longer a file per scheme to read — which is what let two schemes sharing
    one vocabulary drift apart in ten of thirteen entries."""
    if not isinstance(values, dict):
        return {}
    return {str(k): (v or {}) for k, v in values.items()}


def label_of(meta: dict | None, value: str) -> str:
    """What a view calls this value: its `label`, else the value itself.

    One fallback, because there were three — `tag.title()` in the tag pages,
    `""` in the status legend, and the raw value here — so a scheme declaring
    no `label` rendered an empty legend column but a title-cased tag heading
    (ADR-098)."""
    return str((meta or {}).get("label") or value)


