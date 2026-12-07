# luria/materialize.py
"""A pattern that `writes:` a field: what the record derives, stored on the
documents it derives it for.

    patterns:
      thread_line:
        match: (c:CLAIM)-[:tags]->(t:TOPIC)<-[:threads]-(l:LINE)
        writes: line

Every match's first node should hold its last node in `line`. A record that
wants a derived membership seen by every reader — the lint, views, chains,
tools outside luria — stores it rather than computing it in one template.
Stored by hand, every new entry has to remember it; declared here, it is
handled as a converse is (`relations.py`): the lint names each value not
yet stored (`unwritten-patterns`), and `luria link --fix` writes it, after
the converses, so a relation completed in the same run counts.

The field is a reference to the last node's scheme, or a field drawing from
a vocabulary sourced from it (ADR-156); either way `many`, because a derived
value is appended beside what the document already holds, never in place of
it. A reference takes the readable code, a sourced field the term's slug.

Only additions are derived. A stored value the pattern no longer yields may
also have been asserted by a person, and nothing on disk says which, so it
is left; withdrawing it is an edit like any other.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Pending:
    path: Path
    code: str          # the document that should hold the value
    field: str
    value: str         # as it will be written
    target: str        # the code the value names
    pattern: str


def check(name: str, parsed, writes: str, schemes: dict) -> None:
    """Refuse at load a `writes:` the match cannot fill: a field the first
    node's scheme lacks, one whose values cannot name the last node, or one
    holding a single value."""
    where = f"luria.yaml: patterns.{name}.writes"
    first, last = parsed.path.nodes[0].label, parsed.path.nodes[-1].label
    scheme = schemes.get(first)
    if scheme is None:
        return  # an unknown label is `check_patterns`'s refusal
    ref = next((r for r in scheme.references if r.field == writes), None)
    vocab = next((v for v in scheme.vocabularies if v.field == writes), None)
    if ref is not None:
        lands, many = last in ref.scheme, ref.many
        if ref.derived:
            raise ValueError(f"{where}: `{writes}` is the derived side of a "
                             f"pair on {first} — it is computed, never stored")
    elif vocab is not None:
        lands, many = vocab.source == last, vocab.many
    elif any(p.field == writes for p in scheme.plain_fields):
        raise ValueError(
            f"{where}: {first}.{writes} is a plain field — its values name "
            f"no document, so no match's {last} can be one of them; write a "
            f"reference to {last}, or a field drawing from a vocabulary "
            f"sourced from it")
    else:
        raise ValueError(f"{where}: {first} declares no field `{writes}` to "
                         f"write a match's {last} into")
    if not lands:
        raise ValueError(
            f"{where}: {first}.{writes} names "
            f"{', '.join(ref.scheme) if ref is not None else vocab.source or 'words'}"
            f", and the match ends at {last} — the field cannot hold it")
    if not many:
        raise ValueError(
            f"{where}: {first}.{writes} holds one value, and a derived value "
            f"is appended beside what a document holds, never in its place "
            f"— make it `many`")


def _writers() -> dict[str, object]:
    from .config import current
    return {n: p for n, p in current().patterns.items() if p.writes}


def pending() -> list[Pending]:
    """Every value some pattern derives that its document does not hold."""
    writers = _writers()
    if not writers:
        return []
    from .adr_index import load_scheme
    from .aliases import readable
    from .config import current
    from .contract import codes_of, for_scheme
    from .pattern_rules import edges
    from .vocabulary_source import codes
    cfg = current()
    out: list[Pending] = []
    for name, pattern in sorted(writers.items()):
        prefix = pattern.parsed.path.nodes[0].label
        scheme, field = cfg.schemes[prefix], pattern.writes
        ref = next((f for f in for_scheme(scheme).fields
                    if f.name == field and f.reference is not None), None)
        vocab = next((v for v in scheme.vocabularies if v.field == field),
                     None)
        derived = edges(name)
        for doc in load_scheme(scheme):
            wanted = derived.get(doc.code)
            if not wanted:
                continue
            raw = doc.meta.get(field)
            held = set(codes_of(ref, raw) if ref is not None
                       else codes(vocab, raw))
            for target in sorted(wanted - held):
                value = (readable(target) if ref is not None else
                         next(v for v, t in vocab.values_by_name.items()
                              if t.get("code") == target))
                out.append(Pending(doc.path, doc.code, field, value, target,
                                   name))
    return out


def complete(fix: bool = False) -> list[Pending]:
    """What `pending` finds; with `fix`, appended to each document."""
    todo = pending()
    if fix:
        from . import writes
        from .field_edit import add_to_field
        by_path: dict[Path, list[Pending]] = {}
        for entry in todo:
            by_path.setdefault(entry.path, []).append(entry)
        for path, entries in by_path.items():
            text = path.read_text(encoding="utf-8")
            for entry in entries:
                text = add_to_field(text, entry.field, entry.value)
            writes.write_text(path, text)
    return todo


def rows() -> list[str]:
    """The lint's rows: each value not yet stored, and the pattern that
    derives it."""
    from .config import current
    cfg = current()
    return sorted(
        f"{cfg.rel(p.path)}: does not hold `{p.field}: {p.value}`, which "
        f"pattern `{p.pattern}` derives (`luria link --fix` writes it)"
        for p in pending())
