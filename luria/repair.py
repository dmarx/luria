#!/usr/bin/env python3
"""`luria repair` — the source repairs, apart from the views (ADR-068).

    luria repair                 # write every mechanical repair to the sources
    luria repair --prune_stale   # and remove acknowledgements that excuse nothing

A repair is a write to a *source* that the record already implies: a bare
code in prose becomes the link the lint would otherwise demand (ADR-005), a
journal entry filed without `created:` gets the timestamp its path already
asserts (#33), and a configuration reference this project no longer renders
is removed (ADR-059). None of it is a judgement — every repair here is one
the lint reports with this command as its remedy, so the two can never
disagree about what counts.

Repairs and views are two commands because they land in two places. A
source repair touches only the files a branch itself authored, so a
generation job commits it onto the branch, where the review reads it. A view
is a shared file every branch would rewrite, so it is committed on the
default branch only (mantle's publish action, ADR-171). Idempotence is load-bearing: the job
that pushes a repair runs again on the commit it pushed, and a second run
must find nothing to do.
"""

from __future__ import annotations

from pathlib import Path

from . import adr_index, config_doc, doc_refs, journal, link_refs, statuses
from .config import current
from . import writes


def apply(prune_stale: bool | None = None) -> list[Path]:
    """Every mechanical source repair, written: the files that changed.

    One read pass (`read_pass`) around them all: each repair loaded the
    schemes it needed for itself, 116 scheme loads on one repair of
    nucleation, and the pass is keyed on the write generation, so a repair
    still reads what an earlier one wrote."""
    from . import read_pass
    with read_pass.one_pass():
        return _apply(prune_stale)


def _apply(prune_stale: bool | None = None) -> list[Path]:
    """Every mechanical source repair, written: the files that changed.

    `prune_stale` adds the one repair that is opt-in (`luria.prune`, #385):
    removing acknowledgement codes that answer for no site, including those
    the default leaves because the citation may have moved. A flag left as
    None takes its value from the config's `repair:` table, which is how CI
    gets it without the workflow passing it."""
    cfg = current()
    if prune_stale is None:
        prune_stale = cfg.repair["prune_stale"]
    changed: list[Path] = []
    # A code a line wrap split at its hyphen is no code to any scan, so it is
    # rejoined first, and the link fixer then links it in the same pass.
    for rejoined in doc_refs.rejoin_split_codes():
        print(f"rejoined a code split across a line in {cfg.rel(rejoined)}")
        changed.append(rejoined)
    from . import bindings
    from .check_names import LINKING
    _, linked = link_refs.linkify_files(bindings.files(*LINKING), fix=True)
    changed += linked
    # An already-concretized old spelling: reported by `legacy-spellings`,
    # cleared by `link --fix` in its bare form only, and out of
    # concretization's reach because there is no pending rename left to apply
    # (#312). Mechanical, idempotent, and nothing else was going to do it.
    for upgraded in doc_refs.upgrade_legacy_spellings():
        print("upgraded a concretized code's old spelling in "
              f"{cfg.rel(upgraded)}")
        changed.append(upgraded)
    for j in cfg.journals.values():
        for p in journal.populate_created(j):
            print(f"populated `created:` from the path in {cfg.rel(p)}")
            changed.append(p)
    # The same repair, for a scheme document's identity (#219): the filename
    # already asserts the number, so writing it into the frontmatter states
    # what the record implies. This is how a project migrates onto `number:`
    # without anyone typing one — and why the field can be introduced without
    # a `luria upgrade` of its own.
    # A derived alias is recomputed and therefore always true — until someone
    # writes one down. When its source field changes the old spelling stops
    # resolving, so it moves to `formerly:`, where it keeps resolving forever
    # and the fixer starts rewriting it (#219). This is what makes an alias
    # safe to cite durably rather than only to resolve.
    for s in cfg.schemes.values():
        for p in retire_aliases(s):
            print(f"recorded the previous alias in `formerly:` in {cfg.rel(p)}")
            changed.append(p)
    for s in cfg.schemes.values():
        for p in populate_numbers(s):
            print(f"populated `number:` from the path in {cfg.rel(p)}")
            changed.append(p)
    # The converse, on a branch: a temporary document has no number until
    # concretize assigns one (ADR-049), so a typed `number:` is always wrong
    # and always removable (#355).
    for s in cfg.schemes.values():
        for p in clear_temp_numbers(s):
            print(f"removed `number:` from temporary document {cfg.rel(p)} — "
                  "concretize assigns it at merge")
            changed.append(p)
    # A note still riding in `status:` moves to `status_note:`, and an
    # old-form `by CODE` note becomes `superseded_by:` — the same repair: the
    # file states the facts, and now says so in the fields that carry them
    # (ADR-072, ADR-071).
    for s in cfg.schemes.values():
        for p in statuses.populate(s):
            print(f"brought the status fields up to date in {cfg.rel(p)}")
            changed.append(p)
    # An edge is stated once (ADR-174). An entry filed on the derived side of
    # a directed pair moves to the primary side of the other document, or is
    # dropped where that side already holds it, and a second copy of an edge
    # stated once is dropped. A function of the sources with one right
    # answer, so it is a repair (the ADR on what belongs in `repair` and
    # what in `link --fix`).
    from . import relations
    for p in relations.normalize(fix=True):
        print(f"stated each relation once in {cfg.rel(p)}")
        changed.append(p)
    if prune_stale:
        from . import prune
        for p, codes, whole in prune.prune_stale():
            said = "; ".join(codes)
            print(f"removed a directive naming {said} in {cfg.rel(p)} — it "
                  "excuses nothing" if whole else
                  f"removed {said} from a directive in {cfg.rel(p)} — it "
                  "excuses nothing")
            if p not in changed:
                changed.append(p)
    # One-time cleanup for a project upgrading past ADR-059, which stopped
    # rendering the schema reference outside Luria's own tree.
    for p in config_doc.retire():
        print(f"removed {cfg.rel(p)} — the configuration reference now "
              "renders only where its schema lives; this project's own "
              "record is described by views.yaml's `record-description` page")
        changed.append(p)
    return changed


def populate_numbers(scheme) -> list[Path]:
    """Write `number:` into every document of `scheme` that lacks one, from the
    number its filename already carries.

    A temporary document is skipped: it has no number yet by design, and
    `luria concretize` writes the field at the moment it assigns one
    (ADR-049). Idempotent, like every repair here — a second run finds the
    field present and does nothing."""
    from . import config as config_mod
    from .new import write_number
    done: list[Path] = []
    for path in sorted(scheme.dir.glob("*.md")):
        if scheme.temp_of(path) is not None:
            continue
        number = scheme.number_in_name(path)
        if number is None or config_mod._declared_number(path) is not None:
            continue
        text = path.read_text(encoding="utf-8")
        written = write_number(text, number)
        if written != text:
            writes.write_text(path, written)
            done.append(path)
    return done


def clear_temp_numbers(scheme) -> list[Path]:
    """Remove a `number:` line from every temporary document of `scheme`.

    `luria new` leaves the field out of a merge-allocated document and
    `luria concretize` writes it when it assigns the number (ADR-049), so a
    `number:` on a temporary document was typed by hand and states an
    identity the document does not have yet. Left in place it reached a
    trunk once as a second `number:` key beside the one concretize wrote
    (#355). Idempotent: a second run finds no line to remove."""
    from .new import declares_number, drop_number
    done: list[Path] = []
    for path in sorted(scheme.dir.glob("*.md")):
        if scheme.temp_of(path) is None:
            continue
        text = path.read_text(encoding="utf-8")
        if not declares_number(text):
            continue
        writes.write_text(path, drop_number(text))
        done.append(path)
    return done


def retire_aliases(scheme) -> list[Path]:
    """Move a document's superseded alias into `formerly:`.

    The alias at the last commit against the alias now: they differ exactly
    when the field the template reads was edited, and the old spelling is
    then live in citations that nothing else would ever fix. Idempotent — a
    second run finds the entry already recorded.

    Nothing happens without a template, and nothing happens for a spelling
    already recorded, so a record that never edits a source field never sees
    this repair at all."""
    from . import aliases as aliases_mod
    from .field_edit import add_to_field
    if not scheme.alias:
        return []
    done: list[Path] = []
    changed = aliases_mod.changed_since_commit()
    for number, path in scheme.documents().items():
        if changed is not None and path.resolve() not in changed:
            continue
        text = path.read_text(encoding="utf-8")
        meta, _ = adr_index.parse_frontmatter(text)
        now = aliases_mod.render(scheme.alias, meta, scheme, number)
        was = aliases_mod.previous(path, scheme, number)
        if not was or was == now:
            continue
        if any(str(a).strip() == was for a in (meta.get("formerly") or [])):
            continue
        writes.write_text(path, add_to_field(text, "formerly", was))
        done.append(path)
    if done:
        aliases_mod.reset()
    return done


def run(prune_stale: bool | None = None) -> None:
    """Write every mechanical source repair: link bare references, populate
    `created:` from a journal entry's path, move a note out of `status:`
    into `status_note:` and `superseded_by:`, retire a stale configuration
    reference. `--prune_stale` also removes acknowledgement codes that
    answer for no site or match, and directives left naming nothing; it re-scans
    and restores every file if that changed a finding. Each flag left unset
    takes its value from `repair:` in luria.yaml; `--noprune_stale` turns
    it off for one run. Prints what changed;
    a second run changes nothing. Returns
    nothing — Fire would print a return value, and a list of paths is not
    the summary a caller wants."""
    changed = apply(prune_stale=prune_stale)
    print(f"repaired {len(changed)} file(s)")


if __name__ == "__main__":
    import fire
    fire.Fire(run)
