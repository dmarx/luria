# luria/vocabulary_source.py
"""A vocabulary whose terms are read off a scheme's documents.

    vocabularies:
      topics:
        source: TOPIC          # or {scheme: TOPIC, key: slug,
                               #     label: title, blurb: summary}

A document with no `summary` is described by the first paragraph of its body
(`opening_paragraph`), so a term is described wherever its document says
what it is.

The vocabulary's own label and blurb are the scheme's title and blurb
unless it declares them (`_described`): the scheme is the set.

A vocabulary is a shorthand for a tiny scheme (ADR-124). When its terms
need standing, history or relations of their own, they want to be
documents. Promotion (`promote.py`) gets there by rewriting every value to a
typed reference. A sourced vocabulary gets there without touching a single
tagged entry: the values stay bare slugs, and the vocabulary's terms are
read from the documents, one per document, in the scheme's order —
numbered documents first, then those still under a temporary code, so a
term filed in the same contribution as its first use is already a term.

A field drawing from a sourced vocabulary is also a relation to the
documents its values spell (`typed`, `codes`, `relation_facts`): the graph
(`edges.py`), the logic core's facts and the config's consistency check
read it as they read a reference field, so a pattern can walk from an
entry's tags into the terms' own relations, `-[:tags]->(t:TOPIC)-
[:broader*]->`. The value on disk stays a slug.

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

import re
from pathlib import Path

# What a body holds that is not a paragraph: comments and fenced code, which
# may span blank lines, and the blocks that open with a mark. `**bold**` and
# `*emphasis*` open prose, so a list's bullet needs its space.
_SPANS = re.compile(r"<!--.*?-->|^(```|~~~).*?^\1[`~]*[ \t]*$", re.S | re.M)
_MARKED = re.compile(r"#{1,6}\s|[-*+]\s|\d+[.)]\s|>|\||[-*_]{3,}\s*$")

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


def opening_paragraph(body: str) -> str:
    """The first paragraph of a body's prose, as one line; "" when it has
    none. Headings, comments, code, lists, quotes and tables are not prose."""
    for block in re.split(r"\n\s*\n", _SPANS.sub("\n\n", body)):
        lines = block.strip().splitlines()
        # A heading may sit directly on its paragraph, with no blank line.
        while lines and re.match(r"#{1,6}\s", lines[0]):
            lines.pop(0)
        if lines and not _MARKED.match(lines[0].lstrip()):
            return " ".join(" ".join(lines).split())
    return ""


def terms(where: str, source, schemes: dict, root: Path) -> dict[str, dict]:
    """The terms `source` names: value → {label, blurb, code}."""
    from .adr_index import read_document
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
        meta, body = read_document(path)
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
        blurb = (str(meta.get(spec["blurb"]) or "").strip()
                 or opening_paragraph(body))
        if blurb:
            term["blurb"] = blurb
        term["code"] = code
        out[value] = term
    return out


def typed(scheme) -> list:
    """The fields of `scheme` drawing from a sourced vocabulary: each a
    relation to the source scheme's documents, as a reference field is."""
    return [v for v in scheme.vocabularies if v.source]


def relation_facts(prefix: str, scheme) -> list:
    """Each sourced field of `scheme` declared as the relation to its
    terms' documents that it is, in the schema facts both the logic core
    and the config's consistency check read — so a pattern or chain may hop
    over it, and only to the source scheme."""
    from .facts import Fact
    out = []
    for v in typed(scheme):
        out += [Fact("ref", (prefix, v.field)),
                Fact("ref_target", (prefix, v.field, v.source))]
        if v.many:
            out.append(Fact("ref_many", (prefix, v.field)))
    return out


def codes(vocabulary, raw) -> list[str]:
    """The documents a sourced field's values spell, in order. A value no
    document spells is the closed field's finding, and names nothing here."""
    values = raw if isinstance(raw, list) else [] if raw is None else [raw]
    out = []
    for value in values:
        code = (vocabulary.values_by_name.get(str(value)) or {}).get("code")
        if code and code not in out:
            out.append(code)
    return out


def _described(own: dict, scheme: dict) -> dict:
    """The vocabulary's label and blurb, its scheme's title and blurb when it
    declares none: the documents are the set's terms, and the scheme they
    are filed in is the set, already described. Left empty, every reader of
    a vocabulary's label and blurb — the field's description, a value
    page's account of its set — would say nothing (DP-015). A blurb is read
    as one line, since it is printed as one."""
    out = dict(own)
    for mine, its in (("label", "title"), ("blurb", "blurb")):
        if not out.get(mine) and scheme.get(its):
            out[mine] = " ".join(str(scheme[its]).split())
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
        scheme = spec_of(where, table["source"])["scheme"]
        out[name] = {**_described(rest, schemes.get(scheme) or {}),
                     "source": scheme,
                     "terms": terms(where, table["source"], schemes, root)}
    return out
