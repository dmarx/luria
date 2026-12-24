"""Every spelling a document answers to besides its code (ADR-040, #219).

Two kinds, and the difference is the whole of how the fixer behaves:

- **Formerly** — a spelling this document *used* to have, from `formerly:`
  frontmatter. A migrated or concretized document carries its past there,
  the only persistent bookkeeping a migration leaves in the record: config
  describes the present, documents carry their pasts. A reference written
  this way still resolves, draws a `legacy-spellings` warning, and
  `luria link --fix` **rewrites it away**. That loop is what makes a
  migration safe to land while branches are in flight.

- **Also known as** — a spelling derived right now from the document's own
  frontmatter, where the scheme declares a template:

      `schemes.LIT`
      alias = "LIT-{authors[0]}-{year}-{number}"

  `LIT-Kingma-2014-041` resolves to `LIT-041`, and the fixer **leaves it
  alone**: recovering an identifier a reader can interpret is the point, and
  canonicalizing it on write would undo that on the first `--fix`.

The two are opposite instructions to the same fixer over one map, which is
why each entry carries its kind rather than the caller guessing from shape.

An alias is recomputed on every read and is therefore always true — until
someone writes one down. Correct an author and the old spelling stops
resolving, so `luria repair` moves the superseded spelling into `formerly:`,
where it becomes the other kind and keeps resolving forever.

Nothing here is hand-maintained: delete the field, or the template, and the
alias is gone.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .adr_index import parse_frontmatter, read_document
from .config import PREFIX, Config, current

CODE_RE = re.compile(rf"^({PREFIX})[- ]0*(\d{{1,4}})$")

# An alias tail is anything a template can render: words, digits, hyphens.
# Deliberately loose, because precision comes from the map rather than from
# the pattern — a widened shape that matched prose would be a disaster, and
# `legacy_spellings` already names the rule: a string that resolves to no
# document is not a reference. So this decides what to *look up*, never what
# to accept.
ALIAS_RE = re.compile(rf"^({PREFIX})-([A-Za-z0-9][A-Za-z0-9.-]{{0,80}})$")

FORMERLY, ALSO_KNOWN_AS = "fka", "aka"

# Keyed on the Config instance: `config.reset()` mints a new one, so tests
# and long processes invalidate for free without a reset of their own.
_cache: tuple[Config, dict[str, "Alias"]] | None = None


@dataclass(frozen=True)
class Alias:
    """One spelling, what it resolves to, and which kind it is."""
    spelling: str
    code: str
    number: int
    kind: str

    @property
    def superseded(self) -> bool:
        """Whether `luria link --fix` rewrites this away. A past spelling is
        rewritten; a derived one is what the author meant to write."""
        return self.kind == FORMERLY


def canon(code: str) -> str | None:
    """`dp-4`, `DP 4` and `DP-004` are one spelling: `DP-004`."""
    m = CODE_RE.match(code.strip())
    return f"{m.group(1).upper()}-{int(m.group(2)):03d}" if m else None


def render(template: str, meta: dict, scheme, number: int) -> str | None:
    """One document's alias, or None when the template cannot be filled.

    `str.format` over the document's own frontmatter, plus the three values
    the scheme knows — the same template vocabulary a remote URI renders
    through, fed from a different source. A template naming a field this
    document lacks renders nothing rather than a half-spelling: a partial
    alias would resolve for some documents and not others, silently."""
    from . import derive
    values = dict(meta)
    values.update(number=number, prefix=scheme.prefix,
                  code=scheme.code(number))
    out = derive.render(template, values)
    return str(out) if out is not None else None


def alias_map(cfg: Config | None = None) -> dict[str, Alias]:
    """Every spelling → what it resolves to, across every scheme.

    Derived fresh from the documents and cached per config. An entry that
    outlived the frontmatter it came from would be exactly the hand-kept
    ledger ADR-040 rejected — so nothing is stored, only projected.

    The cache is what makes derived aliases affordable: resolution used to
    scan every document on demand, which was fine while the only aliases
    were temporary codes nobody writes on purpose. A spelling people *choose*
    to cite makes that path hot (#219)."""
    global _cache
    cfg = cfg or current()
    if _cache is not None and _cache[0] is cfg:
        return _cache[1]
    out: dict[str, Alias] = {}
    for scheme in cfg.schemes.values():
        for number, path in scheme.documents().items():
            meta, _ = read_document(path)
            code = scheme.code(number)
            if scheme.alias:
                spelling = render(scheme.alias, meta, scheme, number)
                # A derived spelling that collides with a real code loses to
                # it: a document's own name outranks another's nickname.
                if spelling and canon(spelling) is None:
                    out.setdefault(spelling, Alias(spelling, code, number,
                                                   ALSO_KNOWN_AS))
            for old in meta.get("formerly") or []:
                old_code = canon(str(old)) or str(old).strip()
                if old_code:
                    out[old_code] = Alias(old_code, code, number, FORMERLY)
    _cache = (cfg, out)
    return out


def derived_code(spelling: str) -> str | None:
    """The code a scheme's derived alias names — `AREA-runtime` → `AREA-001`
    — or None for anything else.

    Derived spellings only. A `formerly:` spelling is a past the fixer
    rewrites away, so a value written that way stays the `legacy-spellings`
    finding it already is rather than quietly becoming valid."""
    found = alias_map().get(spelling.strip())
    return found.code if found and found.kind == ALSO_KNOWN_AS else None


def readable(code: str) -> str:
    """The spelling a person would write for `code`: its scheme's derived
    alias when there is one (`AREA-001` → `AREA-runtime`), else the code.
    What a tool writes into a document a person reads should be the
    spelling they would have chosen."""
    for spelling, alias in alias_map().items():
        if alias.code == code and alias.kind == ALSO_KNOWN_AS:
            return spelling
    return code


def reset() -> None:
    """Drop the cache — for the migration executor, which edits the very
    frontmatter this map is derived from."""
    global _cache
    _cache = None


def split(code: str) -> tuple[str, int]:
    prefix, number = code.rsplit("-", 1)
    return prefix, int(number)


def changed_since_commit() -> set[Path] | None:
    """The files whose text differs from the last commit's, staged or not, as
    absolute paths; None when git cannot say. A document not among them has the
    committed text, so it renders the committed alias and `previous` has
    nothing to tell: one `git diff` stands in for a `git show` per document."""
    cfg = current()
    try:
        out = subprocess.run(["git", "diff", "--name-only", "-z", "--relative", "HEAD"],
                             cwd=cfg.root, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, OSError):
        return None
    return {(cfg.root / name).resolve() for name in out.split("\0") if name}


def previous(path, scheme, number: int) -> str | None:
    """The alias this document rendered at the last commit, or None.

    Where the old spelling comes from, and the reason it is not stored: the
    record's history is git's, so the previous frontmatter is already written
    down — recording each rendered alias in the document too would be exactly
    the hand-kept ledger ADR-040 rejected, one copy per revision.

    None whenever git cannot answer: a new file, a detached tree, no
    repository at all. Absence of history is not a change of spelling, and a
    repair that guessed here would write a `formerly:` entry naming a
    spelling that never existed."""
    cfg = current()
    try:
        out = subprocess.run(
            ["git", "show", f"HEAD:{path.relative_to(cfg.root).as_posix()}"],
            cwd=cfg.root, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, OSError, ValueError):
        return None
    meta, _ = parse_frontmatter(out)
    return render(scheme.alias, meta, scheme, number) if meta else None
