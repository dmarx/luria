"""What a status *means* in one scheme, declared beside the records.

[ADR-003](../record/decisions.d/ADR-003.md) closed the status vocabulary to
five words and put a lint behind it, on the strength of an audit finding that
every surface guarded by an executable check had held and every surface
governed by prose convention alone had drifted.

The five words held. What that decision did not cover is the layer above them:
**a status means something different in every scheme**, and that meaning has
only ever lived in prose — a template comment and, if a project is diligent, a
decision record. Which is precisely the surface ADR-003 measured as the one
that drifts.

It drifted. A downstream project adopting luria wrote three decisions to say
what its statuses mean, and twice found the record doing something else: a
scheme where fifty-one of fifty-one records sat at the in-force status because
extraction defaulted there and nothing said otherwise, and a sibling scheme
whose template said status carried a judgment that a tag was actually carrying.
Both were caught by a person re-reading, which is what ADR-003 says not to rely
on.

So this is that decision applied one level up, and deliberately not further:

- **The five words stay closed.** Nothing here adds a status. A `statuses.yaml`
  key outside the closed set is an error, not a new word.
- **A scheme may declare which of the five it uses**, and a record whose status
  is not declared fails the lint. That narrows the vocabulary per scheme without
  reopening it.
- **A scheme may say what each one means**, and the meaning renders into the
  generated index — next to the column it explains, where a reader is, rather
  than in a template only the author of a new record ever opens.

Shaped after `tags.yaml`, which does the same job for the other browsing axis:
the vocabulary lives in YAML beside the records, and any *rule* about combining
them lives in `luria.yaml`. Declaring nothing keeps today's behaviour exactly —
all five words, no legend.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

import yaml
from . import writes

# ADR-003's five, kept as the DEFAULT rather than the law (ADR-085).
# A project whose decisions are `Accepted` and `Withdrawn` says so in its own
# `statuses.yaml`, and every check follows its words. What generic code needs
# is not a word but a role: which status means *in force*, and that is
# `active` on the scheme, declared and defaulted long before this.
# The frontmatter key a scheme may back with a vocabulary (#181). Named
# once because two places now reason about it *as a declared field* —
# whether the scheme declared one, and whether a generic loop over the
# declared ones should render it — and they must agree.
FIELD = "status"

DEFAULT_STATUSES = ("Active", "Proposed", "Deferred", "Superseded", "Rejected")

# ADR-003's shape: the word, then optionally an em-dash and a note.
_NOTE_RE = re.compile(r"\s+—\s+")


@dataclass(frozen=True)
class Status:
    """A status: one word from the closed vocabulary, the successor a
    superseded document names, and an optional prose note. Three fields,
    three types:

        status: Superseded
        superseded_by: FX-ADR-032
        status_note: the capital never burned after all

    The word is data, checked against the vocabulary. `superseded_by` is a
    reference — structure, checked and resolved like any declared
    reference, and the typed edge (ADR-071). The note is prose — a
    prose key like `summary:` (ADR-051): rendered, linked by the fixer,
    scanned for citations, for whatever the field cannot say. They used to
    share one scalar, `Superseded — by X`, split in six places with three
    spellings of one regex; that form is still read, reported by the lint,
    and moved by `luria repair`."""
    value: str
    note: str = ""
    superseded_by: tuple[str, ...] = ()

    @property
    def display(self) -> str:
        return display(self)


def display(status: Status, link=None) -> str:
    """`Superseded — by X; note`: the reading a status has always had,
    composed from the fields. `link` renders a successor's code the way
    the surface it lands on wants — a relative link in the index, a
    wikilink on the site — and bare codes are the default."""
    link = link or (lambda code: code)
    parts = []
    if status.superseded_by:
        parts.append("by " + ", ".join(link(c) for c in status.superseded_by))
    if status.note:
        parts.append(status.note)
    return f"{status.value} — {'; '.join(parts)}" if parts else status.value


def parse(raw) -> Status:
    """The combined scalar — `Superseded — by ADR-035` — read apart."""
    text = str(raw or "").strip()
    word, *rest = _NOTE_RE.split(text, maxsplit=1)
    return Status(word.strip(), rest[0].strip() if rest else "")


def successor_field(scheme=None) -> str:
    """The field a retiring document names its replacement in: the scheme's
    `successor` role, which names a reference `luria.yaml` declares. "" when
    there is no scheme in hand or the scheme declares no successor — a name
    this module assumed would be a relation nobody declared."""
    return getattr(scheme, "successor", "") or ""


def retiring(scheme=None) -> tuple[str, ...]:
    """The statuses that retire a document: those the successor field's own
    `required_when` names on `status`, in the order it lists them — what the
    record already declares, on the field that holds the successor
    (ADR-167). The scheme's `retires_on` only where that field states no
    status rule — or where there is no successor field at all — until the
    upgrade step writes one; () when neither says anything."""
    field = successor_field(scheme)
    ref = next((r for r in getattr(scheme, "references", ())
                if r.field == field), None) if field else None
    rule = getattr(ref, "required_when", None)
    if rule is not None and rule.on == "status" and rule.values:
        return tuple(rule.values)
    word = getattr(scheme, "retires_on", "") or ""
    return (word,) if word else ()


def of(meta: dict, scheme=None) -> Status:
    """A document's status from its frontmatter, whichever form it wrote.

    `status_note:` wins when present; a note still riding in `status:` is
    read too, so nothing breaks between the field arriving and the file
    being moved. `scheme` says what the successor field is called; without
    one, or with no successor role declared, no successor is read."""
    meta = meta or {}
    parsed = parse(meta.get("status"))
    note = str(meta.get("status_note") or "").strip()
    field = successor_field(scheme)
    raw = meta.get(field) if field else None
    codes = raw if isinstance(raw, list) else ([raw] if raw not in (None, "") else [])
    return Status(parsed.value, note or parsed.note,
                  tuple(str(c).strip() for c in codes if str(c).strip()))


def normalised(meta: dict) -> dict:
    """`meta` with `status:` read apart into the three-field form.

    The legacy scalar `Superseded — by X; note` puts a qualifier inside the
    value, so the raw frontmatter is not the vocabulary value — which is
    what made `status` look like it needed a bespoke checker. Splitting it
    here, once, at the boundary where frontmatter is read for checking,
    means every generic consumer downstream sees a bare word and needs no
    idea that this field is different (#181).

    The combined form is still reported, by the check whose finding names
    the repair. This only stops it being reported twice."""
    meta = meta or {}
    parsed = parse(meta.get("status"))
    if not parsed.note:
        return meta
    out = dict(meta)
    out["status"] = parsed.value
    out.setdefault("status_note", parsed.note)
    return out


def combined(meta: dict) -> bool:
    """True when `status:` still carries the note — the form to move."""
    return bool(parse((meta or {}).get("status")).note)


# The `status:` block and, if present, the `status_note:` and
# `superseded_by:` blocks: a scalar or list with any indented or `- `
# continuation lines.
_STATUS_BLOCK_RE = re.compile(r"^status:.*(?:\n[ \t]+.*)*", re.MULTILINE)
_NOTE_BLOCK_RE = re.compile(r"^status_note:.*(?:\n[ \t]+.*)*\n?", re.MULTILINE)
def _block_re(field: str) -> re.Pattern:
    """A top-level `field:` block — scalar or list, with any indented or
    `- ` continuation lines."""
    return re.compile(rf"^{re.escape(field)}:.*(?:\n(?:[ \t]+|- ).*)*\n?",
                      re.MULTILINE)
# The old canonical note, `by CODE …`: the shape `luria migrate` used to
# write, read once more so the repair can turn it into the field.
_BY_RE = re.compile(r"^by\s+")


def set_status(text: str, value: str, note: str = "",
               superseded_by=(), scheme=None) -> str:
    """The file text with its status written in the three-field form.

    The one writer of the fields, so the shape has one spelling: the
    migration's tombstone and the index's repair both come through here.
    Existing `status_note:` and `superseded_by:` blocks are replaced, never
    duplicated."""
    lines = f"status: {value}"
    fields = {}
    field = successor_field(scheme)
    if superseded_by:
        if not field:
            raise ValueError(
                f"{getattr(scheme, 'prefix', 'this scheme')} declares no "
                f"`successor` role, so there is no field to name a "
                f"replacement in")
        fields[field] = [str(c) for c in superseded_by]
    if note:
        fields["status_note"] = note
    if fields:
        dumped = yaml.safe_dump(fields, allow_unicode=True, width=10 ** 6,
                                default_flow_style=False, sort_keys=False)
        lines += "\n" + dumped.rstrip("\n")
    text = _NOTE_BLOCK_RE.sub("", text, count=1)
    if field:
        text = _block_re(field).sub("", text, count=1)
    return _STATUS_BLOCK_RE.sub(lambda _: lines, text, count=1)


def successor_in(note: str) -> str | None:
    """The code an old-form `by CODE …` note opens with, or None.

    Read the way prose is read everywhere else — links unwrapped, then the
    scheme-driven finder (ADR-046). This is the repair's reader only: the
    relation itself lives in `superseded_by:`, and nothing infers it from
    prose at check time."""
    from . import doc_refs
    plain = doc_refs.UNLINK_RE.sub(r"\1", note or "").strip()
    opening = _BY_RE.match(plain)
    if not opening:
        return None
    refs = [r for r in doc_refs.find_refs(plain) if r.kind == "scheme"]
    if not refs or refs[0].start != opening.end():
        return None
    return refs[0].describe()


def repair(text: str, scheme=None) -> str | None:
    """A document's text brought to the three-field form, or None when it
    is there already: a note riding in `status:` moves to `status_note:`,
    and a Superseded document whose old-form note opens with `by CODE` gets
    `superseded_by:` — the note dropped when it said only that, kept
    verbatim when it said more. Reads the values through YAML rather than
    by eye, so a quoted multi-line note comes through intact."""
    from .adr_index import parse_frontmatter
    meta, _ = parse_frontmatter(text)
    if not meta:
        return None
    status = of(meta, scheme)
    changed = combined(meta)
    successors = status.superseded_by
    note = status.note
    if (successor_field(scheme) and status.value in retiring(scheme)
            and not successors):
        if code := successor_in(note):
            successors = (code,)
            changed = True
            from . import doc_refs
            plain = doc_refs.UNLINK_RE.sub(r"\1", note).strip()
            if plain == f"by {code}":
                note = ""
    if not changed:
        return None
    return set_status(text, status.value, note, successors, scheme)


def split(text: str, scheme=None) -> str | None:
    """Kept as the name the split was introduced under; `repair` is the
    whole operation."""
    return repair(text, scheme)


def populate(scheme) -> list:
    """Bring every document to the three-field form — a source repair
    `luria repair` runs, like `created:` from a journal entry's path
    (ADR-031): the file already states the facts, and the tree is made to
    say so in the fields that carry them."""
    moved = []
    for path in [*scheme.documents().values(), *scheme.temp_documents().values()]:
        text = path.read_text(encoding="utf-8")
        if (fresh := repair(text, scheme)) is not None:
            writes.write_text(path, fresh)
            moved.append(path)
    return moved


def declared(scheme) -> dict[str, dict]:
    """`{status: {label, blurb}}` as the scheme declares it, or `{}`.

    An empty mapping means "declares nothing", which is the default and leaves
    every check below inert — an unconfigured project must not be told it has a
    problem, and must not be told it is clean either.
    """
    from . import vocabularies
    return vocabularies.declared(scheme.statuses)


def vocabulary(scheme) -> tuple[str, ...]:
    """The words this scheme's documents may use: its own if it declares
    any, the default five otherwise.

    Distinct from `declared()`, which stays "what the file says" — the legend
    renders only for a project that asked for one, and a default nobody wrote
    is not something to publish as though they had."""
    return tuple(declared(scheme)) or DEFAULT_STATUSES


def problems(scheme) -> list[str]:
    """The one thing a declared vocabulary cannot leave out.

    The words are the project's now, but `active` is how every check decides
    what is in force — it is the role the whole citation apparatus rests on.
    A vocabulary omitting it means nothing is ever in force, which silences
    the retired-citation check completely while looking like a working
    configuration. That is the failure this guard exists for; inventing a
    word is not."""
    from .config import current
    words = vocabulary(scheme)
    if scheme.active in words:
        return []
    where = (f"vocabulary {scheme.statuses_vocab!r}" if declared(scheme)
             else "the default vocabulary")
    return [f"luria.yaml: schemes.{scheme.prefix}.active is "
            f"{scheme.active!r}, which {where} does not contain — the "
            f"vocabulary has to hold the word that means in force, or no "
            f"document ever is (have: {', '.join(words)})"]


def undeclared(scheme, status: str) -> bool:
    """True when nothing is checking this scheme's status word.

    Not "the word is wrong" — that is the vocabulary's finding, raised with
    every other controlled field once the scheme declares one. This is the
    case a vocabulary cannot raise: its own absence. A scheme declaring no
    `status` field has no values, so every word passes and the check looks
    clean because it is not there (DP-15).

    Requiring the declaration is #181's second half; it breaks every record
    that predates it, so it ships with the command that writes one."""
    del status
    return not any(v.field == FIELD for v in scheme.vocabularies)


def legend(scheme) -> str:
    """The declared statuses as a markdown table, or `''` when none are.

    Rendered above the index table rather than behind a stub placeholder, so
    that adopting the file is enough to make the meaning visible. A legend
    nobody added a placeholder for is a legend nobody reads, which is the
    failure this exists to fix.
    """
    from . import vocabularies
    vocab = declared(scheme)
    if not vocab:
        return ""
    rows = []
    for status, meta in vocab.items():
        label = vocabularies.label_of(meta, status)
        blurb = meta.get("blurb", "")
        # Sentence-case the first letter only; `str.capitalize()` lowercases
        # everything after it and mangles anything capitalised in the blurb.
        text = f"{blurb[:1].upper()}{blurb[1:]}" if blurb else ""
        rows.append(f"| `{status}` | {label} | {text} |")
    return ("What the status column means in this scheme — the words are "
            "luria's, the meanings are this project's.\n\n"
            "| Status | | Means |\n|---|---|---|\n" + "\n".join(rows) + "\n")


# Below the floor a uniform status is not evidence of anything: three records
# that all happen to be in force is a young scheme, not an unused field.
FLOOR = 10


def _observed(scheme) -> list[str]:
    """Every record's status value in the scheme, trailing notes stripped."""
    from . import adr_index
    found: list[str] = []
    for path in [*scheme.documents().values(), *scheme.temp_documents().values()]:
        meta, _ = adr_index.read_document(path)
        if status := of(meta).value:
            found.append(status)
    return found


def spread(found: list[str]) -> str:
    """`8 Proposed, 2 Superseded, 1 Deferred` — the tail behind a modal status.

    The finding is about a distribution, so the row has to show one. "Every
    record is Active" is a fact a reader can act on; "133/144 at Active" alone
    invites the reply that eleven exceptions exist, and naming them answers it
    in advance."""
    counts = Counter(found).most_common()
    return ", ".join(f"{n} {status}" for status, n in counts[1:])


def uniform(scheme) -> tuple[str, int, int] | None:
    """`(modal status, its count, the total)` when the status field has
    stopped carrying information.

    A status field where every record agrees is indistinguishable from no
    status field, and the difference matters because other machinery reads it:
    `active` decides what counts as retired, and `retired-citations` fires off
    that. A scheme in this state has an enforcement mechanism that cannot fire,
    and the build is green *because* nothing is being judged (#104).

    "Every record" was the original test, on the argument that a corpus whose
    claims all survive is legitimate and so a single retirement proves the
    judgement is live. `uniform_share` is the dial that argument needs at
    scale: a scheme at 133/144 `Active` reads as a tracked attribute and
    behaves as a constant, and the eleven exceptions that silence the check
    are no evidence that the other 133 were ever examined. The default is
    1.0 — exactly the original rule — because lowering it is a claim about
    what a scheme is for, and that belongs to the project.

    `None` below the floor, for a scheme rendered as one document (a
    design-principles page where everything is in force is the expected state,
    not a smell), when the scheme declares a vocabulary of exactly one status,
    which is a project saying so on purpose, and when the scheme sets
    `uniform_ok` — the acknowledgement this finding lacked. See
    `acknowledged_rows` for where that reason surfaces instead.
    """
    if scheme.render == "document" or scheme.uniform_ok:
        return None
    if len(declared(scheme)) == 1:
        return None
    found = _observed(scheme)
    if len(found) < FLOOR:
        return None
    status, count = Counter(found).most_common(1)[0]
    if count / len(found) < scheme.uniform_share:
        return None
    return status, count, len(found)


def uniform_rows() -> list[str]:
    """One line per scheme whose status field carries no information."""
    from .config import current
    rows = []
    for prefix, scheme in current().schemes.items():
        if hit := uniform(scheme):
            status, count, total = hit
            row = f"{prefix}: {count}/{total} at `{status}`"
            if tail := spread(_observed(scheme)):
                row += f" — {tail}"
            rows.append(row)
    return rows


def acknowledged_rows() -> list[str]:
    """One line per scheme whose uniformity a human has vouched for.

    The counterpart to `uniform_rows`. An acknowledged scheme is still
    uniform — nothing there is being judged, and the citation checks still
    cannot fire — so the fact does not stop being true when someone explains
    it. It stops being a *finding* and becomes a note, which is the same
    bargain `inactive-ok:` strikes at a citation site: the reason is
    mandatory, and it renders where the finding would have.
    """
    from .config import current
    rows = []
    for prefix, scheme in current().schemes.items():
        if not scheme.uniform_ok:
            continue
        found = _observed(scheme)
        if len(found) < FLOOR:
            continue
        status, count = Counter(found).most_common(1)[0]
        if count / len(found) >= scheme.uniform_share:
            rows.append(f"{prefix}: {count}/{len(found)} at "
                        f"`{status}` — {scheme.uniform_ok}")
    return rows
