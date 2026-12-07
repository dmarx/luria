# luria/vocabulary_source.py
"""A vocabulary whose terms are read off a scheme's documents.

    vocabularies:
      topics:
        label: Topics
        source: TOPIC          # or {scheme: TOPIC, key: slug,
                               #     label: title, blurb: summary}

A vocabulary is a shorthand for a tiny scheme (ADR-124). When its terms
need standing, history or relations of their own, they want to be
documents. Promotion (`promote.py`) gets there by rewriting every value to a
typed reference. A sourced vocabulary gets there without touching a single
tagged entry: the values stay bare slugs, and the vocabulary's terms are
read from the documents, one per document, in the scheme's order —
numbered documents first, then those still under a temporary code, so a
term filed in the same contribution as its first use is already a term.

The documents are then the one place a term is defined (DP-003), and
everything that reads a vocabulary — a closed field's check, `each:`, an
`axis`, a template — reads these terms as it read declared ones, because
they are resolved here, at load, into the same table.

Retirement is by status, never by deletion, so a retired document is still
a term: entries tagged with it before stay valid. What cannot be read is
refused rather than read as fewer terms (DP-1): a document without the key,
or two documents spelling one key, would otherwise turn into findings on
every entry that uses the term, or a term naming the wrong document.
"""

from __future__ import annotations

from pathlib import Path

# The keys a `source:` mapping takes, with their defaults: the document
# field a term is spelled by, and the fields its label and blurb are read
# from.
DEFAULTS = {"key": "slug", "label": "title", "blurb": "summary"}


def spec_of(where: str, source) -> dict[str, str]:
    """`source:` as a full mapping: `{scheme, key, label, blurb}`."""
    if isinstance(source, str):
        source = {"scheme": source}
    if not isinstance(source, dict) or not source.get("scheme"):
        raise ValueError(f"{where}: `source` names a scheme, as `source: "
                         f"TOPIC` or `source: {{scheme: TOPIC}}`")
    unknown = sorted(set(source) - {"scheme", *DEFAULTS})
    if unknown:
        raise ValueError(f"{where}: unknown key(s) {', '.join(unknown)}; a "
                         f"source takes `scheme`, "
                         f"{', '.join(chr(96) + k + chr(96) for k in DEFAULTS)}")
    return {"scheme": str(source["scheme"]),
            **{k: str(source.get(k) or v) for k, v in DEFAULTS.items()}}


def terms(where: str, source, schemes: dict, root: Path) -> dict[str, dict]:
    """The terms `source` names: value → {label, blurb, code}."""
    from .adr_index import parse_frontmatter
    from .config import Scheme
    spec = spec_of(where, source)
    prefix = spec["scheme"]
    declared = schemes.get(prefix)
    if not isinstance(declared, dict) or not declared.get("dir"):
        raise ValueError(f"{where}: `source: {prefix}` names no scheme this "
                         f"config declares with a `dir` "
                         f"(schemes: {', '.join(sorted(schemes)) or 'none'})")
    scheme = Scheme(prefix=prefix, dir=root / str(declared["dir"]))
    paths = [(scheme.code(n), p) for n, p in scheme.documents().items()]
    paths += [(f"{prefix}-{tail}", p)
              for tail, p in scheme.temp_documents().items()]
    out: dict[str, dict] = {}
    for code, path in paths:
        meta, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
        value = meta.get(spec["key"])
        if value in (None, "") or isinstance(value, (list, dict)):
            raise ValueError(
                f"{where}: {code} has no `{spec['key']}` to spell its term "
                f"by — give it one, so the vocabulary does not lose a term")
        value = str(value)
        if value in out:
            raise ValueError(
                f"{where}: {out[value]['code']} and {code} both spell the "
                f"term {value!r} — a term names one document")
        term = {"label": str(meta.get(spec["label"]) or value).strip()}
        blurb = str(meta.get(spec["blurb"]) or "").strip()
        if blurb:
            term["blurb"] = blurb
        term["code"] = code
        out[value] = term
    return out


def resolve(raw: dict, schemes: dict, root: Path) -> dict:
    """The `vocabularies:` table with each sourced vocabulary's terms read
    in, in the nested form, so the loader reads it like any other."""
    if not any(isinstance(t, dict) and "source" in t for t in raw.values()):
        return raw
    out = dict(raw)
    for name, table in raw.items():
        if not isinstance(table, dict) or "source" not in table:
            continue
        where = f"luria.yaml: vocabularies.{name}"
        if "terms" in table:
            raise ValueError(f"{where}: declares `terms` and a `source`; its "
                             f"terms are declared or read, one or the other")
        rest = {k: v for k, v in table.items() if k != "source"}
        unknown = sorted(set(rest) - {"label", "blurb", "alert"})
        if unknown:
            raise ValueError(f"{where}: a sourced vocabulary describes "
                             f"itself (`label`, `blurb`, `alert`); its terms "
                             f"are its documents, not {', '.join(unknown)}")
        out[name] = {**rest,
                     "terms": terms(where, table["source"], schemes, root)}
    return out
