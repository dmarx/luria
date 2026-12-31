# luria/undescribed.py
"""`undescribed-fields`: a field, relation or vocabulary value with no blurb
(ADR-184).

`undescribed-schemes` reports a scheme the record description can say
nothing about. This is the same gap one level down. mantle shows a note
beside every name and value the record describes, so a missing `blurb` is a
hole a reader sees, and the record description lists the name with nothing
beside it.

    lint:
      describe: [fields, relations, values]
      describe_ok:
        EXEC.short_label: internal, never shown

Three kinds, named in `lint.describe`, so a record can hold relations first
and values later:

- `fields`: each plain field of each scheme, as `SCHEME.field`, and each
  vocabulary, by its name. A field drawing from a vocabulary is described by
  the vocabulary's `blurb` (or, for a sourced one, its scheme's), so the
  vocabulary is reported once, where it is declared, not once per field.
- `relations`: each reference of each scheme, as `SCHEME.field`.
- `values`: each value of each vocabulary, as `vocabulary.value`, once. A
  sourced value is described by its document's summary or opening
  paragraph, so its row names the document.

Off by default: a disclosure, not a guard (DP-010). Acknowledged in config,
since that is where the missing text would go, with a reason; one that
excuses nothing is a row of its own, as `lint.divergent_relations` reports
one.
"""
from __future__ import annotations

from .config import current


def _registered(cfg, prefix: str, field: str, shared: bool = False) -> str:
    """Where a registry declares this scheme's field, so the remedy names
    the one place that describes it everywhere: `relations.NAME.blurb` (or
    `converse_blurb`, on the converse side), `fields.NAME.blurb` for a
    shared field a scheme takes with `use:`. "" when the scheme declares it
    alone (`registry.py`)."""
    raw = cfg._raw or {}
    if shared:
        spec = raw.get("schemes", {}).get(prefix) or {}
        return (f"`fields.{field}.blurb`"
                if field in (raw.get("fields") or {}) and field
                in (spec.get("fields") or {}) and "blurb" not in
                ((raw.get("fields") or {}).get(field) or {}) else "")
    for name, rel in (raw.get("relations") or {}).items():
        if not isinstance(rel, dict):
            continue
        between = rel.get("between") or {}
        if rel.get("field") == field and prefix in between:
            return f"`relations.{name}.blurb`"
        targets = {t for ts in between.values()
                   for t in ([ts] if isinstance(ts, str) else ts)}
        if rel.get("converse") == field and prefix in targets:
            return f"`relations.{name}.converse_blurb`"
    return ""


def _remedy(cfg, prefix: str, field: str, table: str,
            shared: bool = False) -> str:
    local = f"`schemes.{prefix}.{table}.{field}`"
    if registry := _registered(cfg, prefix, field, shared):
        return f"add {registry}, or a `blurb` under {local} for {prefix} alone"
    return f"add one under {local}"


def _missing(cfg) -> dict[str, tuple[str, str]]:
    """key → (kind, row) for everything a checked kind finds undescribed."""
    kinds = set(cfg.describe)
    out: dict[str, tuple[str, str]] = {}
    if "fields" in kinds:
        for prefix, scheme in cfg.schemes.items():
            for f in scheme.plain_fields:
                if not f.blurb:
                    out[f"{prefix}.{f.field}"] = ("fields", (
                        f"{prefix}.{f.field}: a field with no `blurb` — "
                        + _remedy(cfg, prefix, f.field, "fields", True)))
        users: dict[str, list[str]] = {}
        for prefix, scheme in cfg.schemes.items():
            for v in scheme.vocabularies:
                users.setdefault(v.name, []).append(f"{prefix}.{v.field}")
        for name in sorted(cfg.vocabularies):
            if (cfg.vocabulary_meta.get(name) or {}).get("blurb"):
                continue
            meta = cfg.vocabulary_meta.get(name) or {}
            where = (f"`schemes.{meta['source']}.blurb`, or one under "
                     f"`vocabularies.{name}`" if meta.get("source")
                     else f"one under `vocabularies.{name}`")
            fields = users.get(name)
            used = f", which {', '.join(fields)} draw{'s' if len(fields) == 1 else ''} on," \
                if fields else ""
            out[name] = ("fields", (
                f"{name}: a vocabulary{used} with no `blurb` — add {where}"))
    if "relations" in kinds:
        for prefix, scheme in cfg.schemes.items():
            for ref in scheme.references:
                if not ref.blurb:
                    out[f"{prefix}.{ref.field}"] = ("relations", (
                        f"{prefix}.{ref.field}: a relation with no `blurb` — "
                        + _remedy(cfg, prefix, ref.field, "references")))
    if "values" in kinds:
        for name in sorted(cfg.vocabularies):
            for value, term in (cfg.vocabularies[name] or {}).items():
                term = term if isinstance(term, dict) else {}
                if term.get("blurb"):
                    continue
                key = f"{name}.{value}"
                if code := term.get("code"):
                    row = (f"{key}: a value with no `blurb` — give {code} a "
                           f"`summary`, or a paragraph opening its body")
                else:
                    row = (f"{key}: a value with no `blurb` — add one under "
                           f"`vocabularies.{name}`")
                out[key] = ("values", row)
    return out


def _known(cfg) -> set[str]:
    """Every key `describe_ok` may name, described or not, so a stale one can
    say whether the thing is gone or merely described now."""
    keys = set(cfg.vocabularies)
    for prefix, scheme in cfg.schemes.items():
        keys |= {f"{prefix}.{f.field}" for f in scheme.plain_fields}
        keys |= {f"{prefix}.{r.field}" for r in scheme.references}
    for name, values in cfg.vocabularies.items():
        keys |= {f"{name}.{v}" for v in (values or {})}
    return keys


def acknowledged(cfg=None) -> int:
    """How many rows `lint.describe_ok` excuses."""
    cfg = cfg or current()
    return len(set(cfg.describe_ok) & set(_missing(cfg)))


def rows(cfg=None) -> list[str]:
    """The class's rows: what a checked kind finds undescribed and nothing
    excuses, then each acknowledgement that excuses nothing."""
    cfg = cfg or current()
    if not cfg.describe:
        return []
    missing = _missing(cfg)
    found = [row for key, (_, row) in sorted(missing.items())
             if key not in cfg.describe_ok]
    known = _known(cfg)
    for key in sorted(set(cfg.describe_ok) - set(missing)):
        why = ("which names nothing this record declares" if key not in known
               else "which has a `blurb`, or is of a kind `lint.describe` "
                    "does not name")
        found.append(f"lint.describe_ok.{key}: excuses nothing, {why} — "
                     f"drop it")
    return found


def headline(count: int) -> str:
    return (f"{count} field(s), relation(s) or value(s) with no `blurb`, or "
            f"an acknowledgement that excuses nothing (`lint.describe_ok` "
            f"excuses one, with its reason)")
