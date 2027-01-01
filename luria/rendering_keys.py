# luria/rendering_keys.py
"""The keys that asked luria for a page it no longer writes, and the
publication binding that writes each page now (ADR-171, removed at parity).

One mapping, read twice: the loader refuses a record that still sets one
of these keys and names the binding in its message, and `luria upgrade
publication` writes the same bindings into views.yaml and deletes the
keys. Two copies would be two answers to "what replaces this key", and the
upgrade would be the one that drifted (DP-004).

It reads the raw, parsed `luria.yaml`, never a loaded config: the config
these keys are in is the one the loader now refuses.
"""

from __future__ import annotations

from dataclasses import dataclass

# The templates luria shipped whose pages mantle has a layout for.
VALUE_TEMPLATE = "luria:scheme-value.md.j2"
PATTERN_TEMPLATE = "luria:pattern.md.j2"


@dataclass(frozen=True)
class Moved:
    """One key luria no longer reads: `where` it is, the `name` and
    `binding` of the views.yaml `files:` entry that writes its page now, or
    no binding and a `note` when the page has to be moved by hand."""
    where: str
    name: str
    binding: dict | None
    note: str = ""
    # A key with nothing to bind that means nothing now: the upgrade deletes
    # it and says what to do instead (`paths.reports`).
    drop: bool = False
    # A key that still says something once its page is bound, and stays:
    # `render: document` and `output` say a scheme is read as one page there,
    # which a `cite: view` code links into.
    keep: bool = False


# What replaces `site:`: luria staged the record as a Quartz vault until 3.0.
SITE_NOTE = ("luria builds no site since 3.0; mantle's site action does "
             "(how-to/publishing.md#publish-the-site). views.yaml `title` names "
             "the site and `docs` gives it a Docs part")


# What replaces `paths.reports`: luria wrote three reports there until 3.0.
REPORTS_NOTE = ("luria writes no status reports since 3.0. Lay pending "
                "decisions out as a mantle composition bound as "
                "`files.pending-decisions` (how-to/publishing.md#pending-decisions); "
                "the reference status and unbound lineage are `luria lint`'s rows")


# What replaces `paths.docs`: where luria wrote the record description and,
# in its own tree, the configuration reference (ADR-180, item 4).
DOCS_NOTE = ("luria writes no page, so it names no directory for one: each "
             "page is where its views.yaml binding puts it (ADR-180). Delete the "
             "key; `luria upgrade publication` binds a page luria wrote there first")


def _scheme_moves(prefix: str, spec: dict, bound: frozenset[str] | None) -> list[Moved]:
    render = spec.get("render")
    if render == "document":
        # Read as one page: mantle writes it (`scheme-document`) once a
        # binding names it; until then nothing would (ADR-180).
        output = str(spec.get("output") or "")
        if not output or bound is None or output in bound:
            return []
        return [Moved(f"schemes.{prefix}.render", f"{prefix.lower()}-document",
                      {"layout": "scheme-document", "scheme": prefix, "output": output},
                      keep=True)]
    if render is None and "output" not in spec:
        # An index beside the sources was the default, and it is the one case
        # no key names: `luria lint` finds its committed page instead.
        return []
    where = f"schemes.{prefix}.{'render' if render is not None else 'output'}"
    view = str(spec.get("output") or spec.get("dir") or "").rstrip("/")
    if render not in (None, "index"):
        return [Moved(where, "", None, f"`render: {render}` is no rendering luria knows")]
    return [Moved(where, f"{prefix.lower()}-index",
                  {"layout": "scheme-index", "scheme": prefix,
                   "output": f"{view}/README.md"})]


def _view_move(name: str, spec: dict) -> Moved:
    where = f"views.{name}"
    template = str(spec.get("template") or "")
    output = str(spec.get("output") or "")
    each = str(spec.get("each") or spec.get("field") or "")
    if template == VALUE_TEMPLATE and "." in each:
        return Moved(where, name, {"layout": "value-page", "each": each, "output": output})
    patterns = spec.get("patterns") or ([spec["pattern"]] if spec.get("pattern") else [])
    if template == PATTERN_TEMPLATE and patterns:
        return Moved(where, name, {"layout": "outline", "patterns": list(patterns),
                                   "output": output})
    return Moved(where, name, None,
                 f"its template `{template}` is this record's own: write it by hand "
                 f"as a mantle composition or query")


def bound(root) -> frozenset[str]:
    """The outputs views.yaml's `files:` bind, as written (`{term}` and all),
    read raw for the same reason as `luria.yaml`."""
    import yaml
    try:
        views = yaml.safe_load((root / "views.yaml").read_text(encoding="utf-8")) or {}
    except OSError:
        return frozenset()
    files = views.get("files") if isinstance(views, dict) else None
    if not isinstance(files, dict):
        # Malformed: the publication's own reading refuses it by name.
        return frozenset()
    return frozenset(str(b.get("output") or "") for b in files.values() if isinstance(b, dict))


def moves(parsed: dict, bound: frozenset[str] | None = frozenset()) -> list[Moved]:
    """Every key in `parsed` (a luria.yaml, as written) that asks luria for a
    page, in the order the file declares them; `bound` is what views.yaml
    already writes, which answers a key that stays, or None to leave every
    key that stays unasked (`init`, about to bind them)."""
    out: list[Moved] = []
    for prefix, spec in (parsed.get("schemes") or {}).items():
        if isinstance(spec, dict):
            out += _scheme_moves(str(prefix).upper(), spec, bound)
    for name, spec in (parsed.get("chains") or {}).items():
        if isinstance(spec, dict) and spec.get("output"):
            out.append(Moved(f"chains.{name}.output", str(name),
                             {"layout": "chain", "chain": str(name),
                              "output": str(spec["output"])}))
    # A pattern with an `output` had a page, shared by every pattern naming
    # the same output: one outline binding per page, named for its first.
    pages: dict[str, list[str]] = {}
    for name, spec in (parsed.get("patterns") or {}).items():
        if isinstance(spec, dict) and spec.get("output"):
            pages.setdefault(str(spec["output"]), []).append(str(name))
    for output, names in pages.items():
        for name in names:
            out.append(Moved(f"patterns.{name}.output", names[0],
                             {"layout": "outline", "patterns": names, "output": output}))
    for name, spec in (parsed.get("views") or {}).items():
        out.append(_view_move(str(name), spec if isinstance(spec, dict) else {}))
    if "site" in parsed:
        out.append(Moved("site", "site", None, SITE_NOTE, drop=True))
    if isinstance(parsed.get("paths"), dict) and "reports" in parsed["paths"]:
        out.append(Moved("paths.reports", "pending-decisions", None, REPORTS_NOTE, drop=True))
    if isinstance(parsed.get("paths"), dict) and "docs" in parsed["paths"]:
        out.append(Moved("paths.docs", "record", None, DOCS_NOTE, drop=True))
    return out


def _inline(binding: dict) -> str:
    def value(v):
        return f"[{', '.join(map(str, v))}]" if isinstance(v, list) else str(v)
    return "{" + ", ".join(f"{k}: {value(v)}" for k, v in binding.items()) + "}"


def refusal(found: list[Moved], docs_url: str) -> str:
    """The loader's message: every key at once, each with what replaces it."""
    lines = []
    for m in found:
        if m.binding is not None:
            kept = " (the key stays: it says where the page is)" if m.keep else ""
            lines.append(f"  - {m.where}: views.yaml `files.{m.name}: {_inline(m.binding)}`{kept}")
        else:
            lines.append(f"  - {m.where}: {m.note}")
    return ("luria.yaml: luria writes no views since 3.0; mantle's publication "
            "(views.yaml) does (ADR-171). These keys ask luria for a page:\n"
            + "\n".join(lines) + "\n"
            "`luria upgrade publication` writes each binding into views.yaml and "
            "deletes the key, unless it stays; what it cannot move it names. How: "
            f"{docs_url}how-to/publishing.md#upgrade-a-2x-record")
