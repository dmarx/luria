"""The docs lint: what fails a build, and what is only reported.

    luria lint

Checks (each one fails the build):

1. **Docs index** — every markdown page under the docs directory is linked from
   its `README.md`, so the index can't silently drift from the directory.
1b. **Journals** — every entry's path agrees with its `created:` timestamp and
   carries a `title:` (ADR-020); `version:` agrees with `history:` (ADR-019).
2. **Frontmatter** — every document in a reference scheme carries a `status:`
   from the canonical vocabulary and a `title:` that agrees with its body
   heading (ADR-013). "At least one `tags:` entry" (ADR-003) is checked in
   2b now, as `required: true` on whichever field the scheme names as its
   axis — a scheme that declares no taxonomy is not told it is missing one
   (ADR-098).
2b. **Contracts** — what a scheme declares beyond the standard set, compiled
   once per scheme (`luria/contract.py`, #141): fields it `requires`
   (ADR-040), what its `references` hold (ADR-060), and which of its values may
   combine (`fields.<field>.groups`, ADR-054). One pass, each finding
   saying why.
3. **View directories** — a view directory holds only generated files
   (ADR-021), so a hand-written file inside one is a failure. Whether a
   committed view is *current* is the generation job's question, answered by
   `luria index --check` on the default branch (ADR-068): the lint reads
   sources and needs no view on disk, so it runs on a branch as it is.
4. **Bare references** — a document code, a design principle or an issue number
   cited in prose without being a hyperlink (ADR-005). `luria link --fix`
   writes exactly the links this check demands.
5. **Wikilinks** — a `[[CODE]]` is the author asserting a reference (ADR-025):
   resolvable ones await `luria link --fix`; unresolvable ones are an error
   the fixer cannot clear, because the request was explicit.
6. **Reachable anchors** — a fragment link whose target answers to it by
   `<a name=>` alone, which a real navigation reaches and a published site's
   router does not (ADR-099). `luria link --fix` rewrites the
   anchor.

It also prints WARNINGS, which by default never affect the exit code
(ADR-035): references to retired documents, codes that resolve to no document
at all, remote links whose URL is hand-written rather than constructed,
pinned remote documents whose upstream content changed since it was endorsed,
relative link targets that resolve to nothing from where the prose renders,
directives that no longer apply, a count of undecided decisions, and — where
`luria.yaml` asks — each match of a pattern declared `report: true` (a class
named after the pattern), undecided documents many others rest on
(`load-bearing`) and acknowledgements of a retired premise with no expiry
(`unbounded-acknowledgements`). Citing a
`Rejected` decision — or leaving one `Proposed`, or naming another project's
LU-ADR-013 — is often right, so none is an error unless the project says so:
a class named in `lint.fail_on` is promoted to a failure. Either way
`luria reports` writes the full detail as markdown, and an `inactive-ok:` /
`unresolved-ok:` / `url-ok:` / `target-ok:` comment acknowledges a deliberate
one so only the unconsidered ones stay listed — acknowledged rows never fail.

Exit 0 when clean; exit 1 with one line per violation.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

from . import adr_index as builder
from . import (adr_pending, annotations, badges, chains, ci, contract,
               directives, doc_refs, extensions, frontmatter_shape,
               invariants, journal,
               referents, link_targets, narrow_titles, pins, ref_status, remotes,
               relations, statuses, templates)
from . import aliases as aliases_mod
from . import anchors as anchors_mod
from . import config as config_mod
from .config import current

# Pages deliberately absent from the index: the index itself.
INDEX_EXEMPT = {"README.md"}


def check_docs_index(errors: list[str]) -> None:
    cfg = current()
    index = cfg.docs / "README.md"
    if not index.exists():
        return
    text = index.read_text(encoding="utf-8")
    # Two kinds of directory are exempt. A *source* directory holds things a
    # writer files, not pages a reader browses — the thing a reader opens is
    # the view. A *view* directory is wholly generated and carries its own
    # index (the decision index, a journal's book list), so the docs index
    # links the entrypoint and the rest indexes itself (ADR-021).
    exempt = ({s.dir for s in cfg.schemes.values()}
              | {s.view for s in cfg.schemes.values() if s.render == "index"}
              | {s.vocab_dir(f) for s in cfg.schemes.values()
                 if s.render == "index" for f in s.grouped_fields}
              | {j.dir for j in cfg.journals.values()}
              | {j.output for j in cfg.journals.values()}
              # A view rendered per term (`each:`) owns its pages' directory
              # as a tag directory is owned: `view_dirs` sweeps its orphans.
              | {v.output.parent for v in cfg.views.values() if v.each}
              | {cfg.reports})
    pages = sorted(cfg.docs.glob("*.md"))
    for sub in sorted(p for p in cfg.docs.iterdir() if p.is_dir()):
        if sub not in exempt:
            pages += sorted(sub.glob("*.md"))
    for page in pages:
        rel = page.relative_to(cfg.docs)
        if str(rel) in INDEX_EXEMPT:
            continue
        # A page is "indexed" when README.md links its relative path.
        if f"({rel})" not in text:
            errors.append(f"{cfg.rel(index)}: missing index entry for {rel}")


def check_frontmatter(errors: list[str]) -> None:
    cfg = current()
    for scheme in cfg.schemes.values():
        # Temporary documents (ADR-049) are first-class on their branch, so
        # they meet the same frontmatter bar as numbered ones — a temp doc
        # that would fail the lint after concretization should fail it now,
        # while its author still has the context loaded.
        for path in [*scheme.documents().values(),
                     *scheme.temp_documents().values()]:
            rel = cfg.rel(path)
            text = path.read_text(encoding="utf-8")
            frontmatter_shape.check(errors, rel, text)
            meta, body = builder.parse_frontmatter(text)
            if not meta:
                errors.append(f"{rel}: no YAML frontmatter (see _template.md)")
                continue
            check_title(errors, rel, meta, body)
            check_formerly(errors, rel, meta, path.stem)
            status = statuses.of(meta, scheme)
            if not status.value:
                errors.append(f"{rel}: no `status:` in frontmatter")
            elif statuses.combined(meta):
                # The tree states both facts in one scalar; the remedy is
                # the repair `luria index` already runs (ADR-031).
                errors.append(
                    f"{rel}: `status:` carries a note — `luria repair` moves "
                    f"it to `status_note:`")
            elif statuses.undeclared(scheme, status.value):
                # Only when the scheme declares no `status` vocabulary, so
                # nothing checks the word. Where it does declare one, the
                # check is the vocabulary's, in `check_contracts` with every
                # other controlled field — one implementation (DP-4).
                errors.append(
                    f"{rel}: status {status.value!r} is unchecked — the "
                    f"{scheme.prefix} scheme declares no `status` "
                    f"vocabulary, so any word passes and the absence looks "
                    f"exactly like a clean check "
                    f"(`luria upgrade statuses` writes one)")
            # "Superseded names its successor" used to be a branch here.
            # It is a `required_when` on the built-in field now, checked with
            # every other obligation in `check_contracts` (ADR-071 stated
            # with the mechanism rather than beside it).
            # "Every entry carries tags" used to be a branch here, naming
            # a field the code assumed. It is `required: true` on the axis
            # field now, checked in `check_contracts` with every other
            # obligation — one implementation, and a scheme with no axis is
            # not told it is missing one (ADR-098).



def check_form_text(errors: list[str]) -> None:
    """A prose field still saying what the scheme's `_template.md` says is
    the form's text, not the document's — a summary that reads "one-paragraph
    description of the decision" in the index. Write it, or drop the key."""
    cfg = current()
    for scheme in cfg.schemes.values():
        for path in [*scheme.documents().values(),
                     *scheme.temp_documents().values()]:
            meta, _ = builder.read_document(path)
            for key in templates.form_text(scheme, meta or {}):
                fallback = (" — the index falls back to the title"
                            if key == "summary" else "")
                errors.append(
                    f"{cfg.rel(path)}: `{key}:` still says what "
                    f"{cfg.rel(scheme.dir / templates.TEMPLATE_NAME)} says — "
                    f"the form's words, not this document's; write it, or "
                    f"drop the key{fallback}")


def check_title(errors: list[str], rel: str, meta: dict, body: str) -> None:
    """`title:` is the source of truth, and the body's H1 repeats it.

    Two copies of one string is the drifting projection DP-3 names, and the
    filename no longer carries a third (ADR-013). The H1 can't simply be
    dropped — someone reading the file on its own needs a heading — so this is
    rung 2: keep the copy, guard the property that they agree."""
    title = str(meta.get("title") or "").strip()
    if not title:
        errors.append(f"{rel}: no `title:` in frontmatter (see ADR-013)")
        return
    first = next((ln for ln in body.splitlines() if ln.startswith("#")), "")
    # `# CODE: Title` and `# Title` both agree with `title: Title` (#405): the
    # property guarded is the agreement, not the prefix. Only the document's
    # own code is stripped, so a title shaped like a code is compared whole.
    heading = builder.heading_title(first, Path(rel).stem) if first else ""
    if heading and heading != title:
        errors.append(
            f"{rel}: `title:` and the body heading disagree — "
            f"{title!r} vs {heading!r}")


def check_formerly(errors: list[str], rel: str, meta: dict, code: str) -> None:
    """A `formerly:` list naming the document's own code.

    `formerly:` holds the addresses a document used to have, so its own
    address can never be one of them. The way one gets there is a rewrite of
    temporary codes to concrete ones that runs over the whole file, the
    `formerly:` block included: the entry that recorded the temporary code
    becomes the document's own code, and the old address is lost. Nothing
    else notices, since the entry still parses and an alias to oneself
    resolves. Always wrong, and the mechanical fix is to delete the line; the
    lost code, if it matters, is in git history."""
    held = meta.get("formerly") or []
    items = held if isinstance(held, (list, tuple)) else [held]
    if any(str(item).strip() == code for item in items):
        errors.append(
            f"{rel}: `formerly:` lists {code}, this document's own code — "
            f"a past address cannot be the present one; a rewrite of "
            f"temporary codes probably reached the `formerly:` block, so "
            f"restore the temporary code from history or delete the line")


def check_status_vocabulary(errors: list[str]) -> None:
    """A `statuses.yaml` key outside ADR-003's five words.

    Narrowing the vocabulary per scheme is the point; extending it is not, and
    a file naming `Accepted` would render a legend and silence nothing — it
    would look like it was working, which is the worst way for a config file to
    be wrong."""
    for scheme in current().schemes.values():
        errors.extend(statuses.problems(scheme))


def check_reserved_prefix(errors: list[str]) -> None:
    """A scheme declared in the reserved fixture namespace (ADR-093).

    Always wrong and always mechanically fixable, which is why it is an error
    and not a report: the namespace exists so that a project's test suite can
    spell codes nobody claims, and a project that claims one has quietly taken
    that guarantee away from itself — its own fixture codes start resolving,
    and the failure looks exactly like success until a real document lands on
    the number.

    The check reads the config, not the record, so it fires at declaration
    time, before the first document makes the prefix expensive to change."""
    for prefix in current().schemes:
        if config_mod.in_fixture_namespace(prefix):
            errors.append(
                f"luria.yaml: scheme {prefix} is in the reserved fixture "
                f"namespace {config_mod.FIXTURE_NAMESPACE}\u2026 — pick another "
                "prefix, or `rename_scheme` it if it already has documents")


def check_contracts(errors: list[str]) -> None:
    """Each scheme's contract, enforced — what it `requires`, what its
    `references` hold, which of its grouped values combine (ADR-040, ADR-060,
    ADR-054). Compiled once per scheme and checked in one pass over its
    documents (#141), where there used to be one pass per table.

    Opt-in, all of it: a scheme declaring none of the three compiles to an
    empty contract and this is silent for it, which is every record that
    predates the tables. A breach is a hard error, not a status class — a
    malformed entry is a defect in the document, and declaring the table
    was the opt-in (ADR-054)."""
    cfg = current()
    known: dict[str, set[str]] = {}
    # One reader for the whole run: a much-cited paper is otherwise re-parsed
    # once per document that cites it (#233).
    resolve = referents.Lookup()
    for scheme in cfg.schemes.values():
        c = contract.for_scheme(scheme)
        if c.empty:
            continue
        for field in c.fields:
            for target in contract.targets(field):
                if target not in known:
                    known[target] = contract.resolvable(target)
        for path in [*scheme.documents().values(),
                     *scheme.temp_documents().values()]:
            meta, _ = builder.read_document(path)
            if not meta:
                continue          # check_frontmatter already said so
            # A `status:` still carrying its note is one mistake with one
            # finding, raised where the repair is named. Reading it apart
            # here keeps the contract's checker generic (#181).
            meta = statuses.normalised(meta)
            errors.extend(contract.violations(c, cfg.rel(path), meta, known,
                                              resolve))


def check_numbers(errors: list[str]) -> None:
    """A document's `number:` and its filename have to agree (#219).

    The same check `check_journals` makes about `created:` and an entry's
    path, for the same reason: identity lives in the frontmatter, the name on
    disk is a projection of it, and a projection that disagrees with its
    source means every reader picks a different one. Here the stakes are
    concrete — `documents()` reads the field, while a link target is written
    from the code, so a disagreement resolves references to a filename that
    is not there.

    A violation rather than a report, and not repaired automatically: which
    of the two is right is a question only the author can answer, and
    renaming on a guess would move a document's identity. An *absent* `number:`
    is the repairable case, and `luria repair` handles it from the path."""
    cfg = current()
    from .new import declares_number
    for scheme in cfg.schemes.values():
        for path in sorted(scheme.dir.glob("*.md")):
            if scheme.temp_of(path) is not None:
                # No number exists until concretize assigns one (ADR-049);
                # a typed one became a duplicate key on the trunk (#355).
                if declares_number(path.read_text(encoding="utf-8")):
                    errors.append(
                        f"{cfg.rel(path)}: a temporary document declares "
                        "`number:` — concretize assigns the number at merge "
                        "and writes the field then; `luria repair` removes "
                        "this line")
                continue
            declared = config_mod._declared_number(path)
            named = scheme.number_in_name(path)
            if declared is None or named is None or declared == named:
                continue
            errors.append(
                f"{cfg.rel(path)}: `number: {declared}` but the filename says "
                f"{named} — identity is the field, so this document answers "
                f"to {scheme.code(declared)} while its file is named for "
                f"{scheme.code(named)}; rename the file or correct the field")


def check_alias_collisions(errors: list[str]) -> None:
    """Two documents rendering one alias (#219).

    A violation rather than a report, because a spelling that resolves to two
    documents makes every citation through it ambiguous — worse than a stale
    reference, which at least points somewhere definite.

    Not auto-disambiguated. An automatic suffix is order-dependent and would
    silently renumber when a third document arrives; the fix is the template,
    and including `{number}` in it makes collisions impossible by
    construction, since the number is what `luria concretize` guarantees
    unique."""
    cfg = current()
    for scheme in cfg.schemes.values():
        if not scheme.alias:
            continue
        rendered: dict[str, list[int]] = {}
        for number, path in scheme.documents().items():
            meta, _ = builder.read_document(path)
            spelling = aliases_mod.render(scheme.alias, meta, scheme, number)
            if spelling:
                rendered.setdefault(spelling, []).append(number)
        for spelling, numbers in sorted(rendered.items()):
            if len(numbers) > 1:
                codes = ", ".join(scheme.code(n) for n in sorted(numbers))
                errors.append(
                    f"luria.yaml: schemes.{scheme.prefix}.alias renders "
                    f"`{spelling}` for {codes} — one spelling cannot answer "
                    f"for {len(numbers)} documents; add `{{number}}` to the "
                    f"template, or a field that tells them apart")


def _unique_domains(scheme) -> list[tuple[str, str]]:
    """Every (field, declaring key) this scheme says is unique.

    A group contributes each of its fields separately — see `FieldGroup.unique`
    for why the values are not pooled across them."""
    domains = [(f.field, f"fields.{f.field}")
               for f in scheme.plain_fields if f.unique]
    for group in scheme.field_groups:
        if group.unique:
            domains += [(f, f"field_groups.{group.name}") for f in group.fields]
    return domains


def _values(meta: dict, field: str) -> list[tuple[str, str]]:
    """What this document holds in `field`, as (compared, as written).

    Compared case-folded and stripped: a DOI is case-insensitive by
    specification and a trailing space is nobody's intent, so treating those
    as two identifiers would let the duplicate through — which is the whole
    failure being checked for. Both halves are kept because the report has to
    quote a spelling somebody can find in a file, and the folded form is one
    nobody wrote. A scalar reads as a list of one, the same coercion
    `invariants` makes for cardinality."""
    held = meta.get(field)
    if held is None:
        return []
    items = held if isinstance(held, (list, tuple)) else [held]
    written = [str(v).strip() for v in items]
    return [(w.casefold(), w) for w in written if w]


def check_unique_fields(errors: list[str]) -> None:
    """Two documents holding one value in a field declared unique (#165).

    Every existing check asks whether a pointer resolves. This asks the
    converse — whether two documents resolve to the SAME place — and nothing
    did. The case that prompted it: repairing one note's `arxiv:` landed it
    on an identifier another note had held correctly all along, and the lint
    stayed clean through a corpus that now held two readings, two statuses
    and two curation judgements for one paper. Citation repair is exactly the
    operation that collides two documents onto one source, because the wrong
    identifier was what kept them apart.

    A violation rather than a warning, and the line is where the finding
    comes from. The warning classes are what Luria notices on its own —
    citing a retired document is often correct, so it is reported and left to
    a person. This is a constraint the PROJECT declared: it said no two
    documents share this value, and two do.

    Nothing is checked until something says `unique`, for the reason
    `invariant` is opt-in. DP-10 wants a check ON by default, and the answer
    is that what gets defaulted here is not the check but WHICH FIELD
    IDENTIFIES, which Luria cannot infer: over every field this would report
    a `status` collision for every document in the corpus. The shape that
    could default on — uniqueness over the fields a remote already resolves
    — is named in ADR-111 and deferred, because it would change what a
    green build means for records that never asked.

    **A duplicate retired into its survivor is not a collision, it is the
    resolution.** Retire-by-status means the losing document stays, keeping
    its body and its identifier, so a record that has answered this finding
    correctly still holds both values — and a check that fired on it would
    make the answer look like the defect. What clears the pair is the
    POINTER, not a status: the retired note names the one it lost to, in the
    field the scheme already uses for succession. A document retired for its
    own unrelated reasons, naming something else, still collides."""
    for scheme in current().schemes.values():
        domains = _unique_domains(scheme)
        if not domains:
            continue
        docs = {n: builder.read_document(p)[0]
                for n, p in scheme.documents().items()}
        for field, where in domains:
            holders: dict[str, list[tuple[int, str]]] = {}
            for number, meta in docs.items():
                for compared, written in _values(meta, field):
                    holders.setdefault(compared, []).append((number, written))
            for _, held in sorted(holders.items()):
                if len(held) < 2:
                    continue
                sharing = {scheme.code(n) for n, _ in held}
                # Drop everyone who has already yielded to a fellow holder.
                left = [(n, w) for n, w in held
                        if not (sharing - {scheme.code(n)})
                        & _successors(docs[n], scheme)]
                if len(left) < 2:
                    continue
                codes = ", ".join(scheme.code(n) for n, _ in sorted(left))
                # Every spelling that matched, so a reader who sees two
                # values quoted knows the comparison folded case or space
                # rather than wondering why the check fired.
                spellings = " / ".join(f"`{w}`" for w in
                                       dict.fromkeys(w for _, w in left))
                remedy = (f"retire all but one, naming the survivor in "
                          f"`{scheme.successor}:`" if scheme.successor else
                          "keep one, and declare a `successor` reference if "
                          "the others should retire into it")
                errors.append(
                    f"luria.yaml: schemes.{scheme.prefix}.{where} declares "
                    f"`{field}` unique, and {spellings} is held by {codes} — "
                    f"one value cannot identify {len(left)} documents; "
                    f"{remedy}")


def _successors(meta: dict, scheme) -> set[str]:
    """The codes this document names as what replaced it, upper-cased."""
    held = meta.get(scheme.successor) if scheme.successor else None
    if held is None:
        return set()
    items = held if isinstance(held, (list, tuple)) else [held]
    return {str(v).strip().upper() for v in items}


def check_journals(errors: list[str]) -> None:
    """A journal entry's path is derived from its `created:` timestamp, and the
    two have to agree — otherwise the ordering the whole scheme rests on says
    one thing and the frontmatter says another (ADR-020). Also: an entry needs
    a title, because the title is what the book's contents list shows."""
    cfg = current()
    for name, jrnl in cfg.journals.items():
        for path in sorted(jrnl.dir.rglob("*.md")):
            if path.name == "_template.md":
                continue
            rel = cfg.rel(path)
            text = path.read_text(encoding="utf-8")
            frontmatter_shape.check(errors, rel, text)
            meta, _ = builder.read_document(path)
            created = journal.parse_created(meta.get("created"))
            if created is None:
                # An inferrable field names its own remedy (#33); one with no
                # witness left is a question only the author can answer.
                if journal.created_from_path(path) is not None:
                    errors.append(f"{rel}: no `created:` timestamp — "
                                  "`luria repair` populates it from the path")
                else:
                    errors.append(f"{rel}: no `created:` timestamp, and the "
                                  "path doesn't imply one (see _template.md)")
                continue
            want = journal.path_for(jrnl, created)
            if path != want:
                errors.append(f"{rel}: `created:` says it belongs at "
                              f"{cfg.rel(want)} — run `luria new` to file "
                              "entries, or move it")
            if not str(meta.get("title") or "").strip():
                errors.append(f"{rel}: no `title:` — it is what the {name} "
                              "book's contents list shows")


def check_version_history(errors: list[str]) -> None:
    """`version:` and `history:` have to agree.

    Correcting a document in place is only honest because the correction is
    visible ([ADR-019](../record/decisions.d/ADR-019.md)), and nothing was checking
    that the visible part exists. A bumped version with no history entry is a
    silent revision wearing a version number."""
    cfg = current()
    for scheme in cfg.schemes.values():
        for path in scheme.documents().values():
            meta, _ = builder.read_document(path)
            version = int(meta.get("version", 1) or 1)
            history = meta.get("history") or []
            rel = cfg.rel(path)
            if version > 1 and not history:
                errors.append(
                    f"{rel}: version {version} with no `history:` — a "
                    "correction is only honest if it says what changed "
                    "(see ADR-019)")
            elif history:
                last = history[-1].get("version") if isinstance(history[-1], dict) else None
                if last != version:
                    errors.append(
                        f"{rel}: `history:` ends at version {last!r} but the "
                        f"document says {version}")


def check_views(errors: list[str],
                rendered: dict[Path, str] | None = None) -> None:
    """A template that does not render (ADR-130). Views are rendered
    on the default branch only, so without this a typo in a code, a field
    or a template's syntax would merge clean and fail the job after it."""
    from . import views
    errors.extend(views.errors(rendered))


def check_view_dirs(errors: list[str],
                    rendered: dict[Path, str] | None = None) -> None:
    """A view directory holds only generated files (ADR-021), so a
    hand-written file inside one is a violation — computed against what the
    generator would write, in memory, so the check reads sources and writes
    nothing.

    Staleness — a committed view that differs from the generator's output —
    is not checked here. It is a property of the default branch, where the
    views are committed, and `luria index --check` in the generation job
    answers it there (ADR-068); a branch carries the default branch's copies
    and has nothing to be stale against. For the same reason a file in a view
    directory that says it was generated is left alone: it is a view the
    generator no longer writes, which `luria index` deletes and `--check`
    reports, not something a person wrote."""
    cfg = current()
    for path in builder.staleness(rendered).orphaned:
        if "luria index" in path.read_text(encoding="utf-8"):
            continue
        errors.append(f"{cfg.rel(path)}: not something the generator wrote — "
                      "a view directory holds only generated files (ADR-021); "
                      "file the content as a source")


def workflow_temp_code_lines() -> list[str]:
    """A temporary code (ADR-049) cited from a workflow file, one line per
    site. `luria concretize` rewrites the code with everything else when the
    decision is numbered, and the workflow's own token cannot push a change
    under `.github/workflows/` — so on that token the generation job's
    commit is refused whole. A job pushing with a token that has workflow
    write has no such problem, which is why this is a warning class and not
    a violation: the project says which token it runs on by naming
    `workflow-temp-codes` in `fail_on`, or not."""
    cfg = current()
    patterns = [s.temp_pattern for s in cfg.schemes.values()]
    found: list[str] = []
    for path in sorted(cfg.root.glob(".github/workflows/*.y*ml")):
        text = path.read_text(encoding="utf-8")
        for regex in patterns:
            for m in regex.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                found.append(f"{cfg.rel(path)}:{line}: {m.group(0)}")
    return found


def check_wikilinks(errors: list[str]) -> None:
    """A wikilink is the author asserting "this is a reference" (ADR-025), so
    both failure modes are violations, with different remedies: a resolvable
    one just hasn't been fixed yet, and an unresolvable one is a request the
    machinery cannot honour — which must be said, not skipped (DP-1)."""
    cfg = current()
    for path in doc_refs.doc_files():
        text = path.read_text(encoding="utf-8")
        for w in doc_refs.wikilinks(text, path):
            rel = cfg.rel(path)
            if w.relation and not annotations.holds(path, w.relation):
                errors.append(
                    f"{rel}:{w.line}: [[{w.relation}::{w.inner}]] names "
                    f"`{w.relation}`, which is no reference field this "
                    "document's scheme has — there is nowhere to hold the "
                    "relation it states")
            elif w.target is None:
                errors.append(
                    f"{rel}:{w.line}: [[{w.inner}]] resolves to nothing this "
                    "project can link — a typo, an unregistered prefix, or a "
                    "self-link")
            else:
                errors.append(f"{rel}:{w.line}: [[{w.inner}]] is not yet a "
                              "link — run `luria link --fix`")


def check_anchors(errors: list[str],
                  rendered: dict[Path, str] | None = None) -> None:
    """A fragment link that does not reach what it names.

    Two shapes. `<a name=>` alone is addressable in the repository and on
    GitHub, where a fragment is a real navigation, and not on the site the
    record publishes to, whose router scrolls with `getElementById` — so the
    link works everywhere a contributor checks and fails where readers use
    it (ADR-099). Nothing at all is the plainer case, and it became
    checkable only once luria owned a slugger of its own: a heading's anchor
    is the publisher's, and a check that guessed at it would report links
    that work (ADR-100).

    Read against the RENDER, not the committed tree — see
    `anchors.documents`."""
    cfg = current()
    for f in anchors_mod.scan(anchors_mod.documents(rendered), cfg.is_generated,
                              cfg.link_base):
        where = (f"{cfg.rel(f.source)}:{f.line}: `#{f.fragment}` "
                 f"in {cfg.rel(f.target)}")
        if f.kind == "name-only":
            # A view's anchor is the generator's, so the remedy is a code
            # change and not an edit to the page the next build would erase.
            fix = ("the generator writes it that way"
                   if f.generated else "run `luria link --fix`")
            errors.append(f"{where} is reachable by `<a name=>` only, which a "
                          f"published site cannot scroll to — {fix}")
        else:
            errors.append(f"{where} reaches no heading and no `id` — a "
                          f"reworded heading, a typo, or a link written "
                          f"against a page that has moved on")


def cite_target_lines() -> list[str]:
    """`cite = "page"` in a record whose pages are not published.

    The two halves of ADR-094 have to travel together. `cite = "page"` sends
    a citation of DP-003 to that principle's own page rather than to an
    anchor in the assembled view — which is right, and is the durable
    address, because a page's path does not move when somebody rewords a
    heading. It is also only an address if the page exists: a site that
    excludes the scheme's sources does the one thing it can and sends the
    reader to the repository. ADR-094 measured that when `publishable()`
    still withheld them — links redirected off-site went from 10 to 195.

    `publishable()` no longer withholds them by derivation, so this is now
    reachable only on purpose, through `site.exclude`. On purpose is exactly
    when it needs saying: the config asks for durable citations and the
    publishing rules withhold the thing they resolve to, and every citation
    silently becomes a link out of the site.

    A warning rather than an error. A record may publish nowhere, or publish
    a subset deliberately, and this cannot tell which — but it can say that
    the two settings disagree (ADR-035)."""
    from . import site as site_mod
    cfg = current()
    out: list[str] = []
    if not cfg.site.publish:
        return out                  # no site, so nothing resolves anywhere
    schemes = [s for s in cfg.schemes.values()
               if s.render == "document" and s.output and s.cite == "page"]
    if not schemes:
        return out
    published = set(site_mod.publishable(cfg))
    for scheme in schemes:
        withheld = [p for p in scheme.documents().values()
                    if p not in published]
        if not withheld:
            continue
        out.append(
            f"schemes.{scheme.prefix}.cite is 'page', but "
            f"{len(withheld)} of this scheme's document(s) are not published "
            f"— `site.exclude` withholds the page every citation of a "
            f"{scheme.prefix} code resolves to, so each one becomes a link "
            f"out of the site (first: {cfg.rel(withheld[0])})")
    return out


def check_bare_refs(errors: list[str]) -> None:
    """A reference the reader can't follow is a reference they have to grep for.
    Document codes, design principles and issue numbers are hyperlinks in prose
    — everywhere the same rules the fixer uses say they can be (ADR-005)."""
    cfg = current()
    adrs, anchors = doc_refs.adr_paths(), doc_refs.dp_anchors()

    def scan_one(path) -> list[str]:
        text = path.read_text(encoding="utf-8")
        # `rewritable_refs` is what the fixer would write — unresolvable codes,
        # self-references and rewrites the frontmatter wouldn't survive are
        # already excluded, so lint never demands something `--fix` won't do.
        return [f"{cfg.rel(path)}:{ref.line}: {ref.describe()} is not a link — "
                "run `luria link --fix`"
                for ref in doc_refs.rewritable_refs(text, path, adrs, anchors)]

    # One file, one unit, scanned wide (ADR-026); `pmap` keeps input order,
    # so the report reads the same at any width.
    from .parallel import pmap
    for found in pmap(scan_one, doc_refs.doc_files()):
        errors.extend(found)


# The enforcement dial's vocabulary (ADR-035): a class named in
# `lint.fail_on` fails the build instead of printing. Only
# UNACKNOWLEDGED rows ever reach a class, so the directives stay the escape
# hatch under enforcement — the dial changes the consequence, not the
# accounting.
FAILABLE = ("retired-citations", "unresolved-codes", "foreign-temp-codes",
            "unresolved-citations",
            "hand-written-urls",
            "broken-targets", "remote-drift", "inert-status",
            "legacy-spellings", "split-codes", "narrow-titles", "stale-directives",
            "template-drift", "broken-chains", "retired-transclusions",
            "view-drift",
            "one-sided-relations", "derived-relations",
            "undirected-relations", "divergent-relations",
            "unbound-relations", "unbound-lines",
            "unrecorded-relations", "unannotated-relations",
            "unexplained-relations", "bad-annotations",
            "spent-upgrades",
            "pending-documents", "unlinted-files", "workflow-temp-codes",
            "unlinked-site", "undescribed-schemes", "load-bearing",
            "unbounded-acknowledgements")

# Classes `lint.mute` may suppress: every failable class, plus
# `acknowledged-uniformity` — which is not failable (a project cannot promote
# its own acknowledgement to a failure) and is exactly the kind of standing
# note a project may reasonably not want repeated on every run.
#
# No class is exempt, which is a deliberate choice and the symmetric one:
# `fail_on` already lets a project make any class fatal and defaults to making
# none of them so, and a tool that decides for a project which of its own
# findings it is allowed to stop reading is asserting an authority it has not
# earned. The cost is that a project can hide something it should not, and
# `luria reports` still renders the full accounting either way — muting
# changes what the command prints, not what the record says.
MUTABLE = FAILABLE + ("acknowledged-uniformity",)

# Every class name luria itself emits. A pattern declared `report: true` is a
# class named after the pattern (`pattern_report.py`), so a pattern may not
# take one of these names — refused at load, in `config._patterns`.
BUILTIN_CLASSES = MUTABLE + ("expired-directives",)


def reported_patterns() -> tuple[str, ...]:
    """The classes this record adds, one per pattern declared `report: true`."""
    return tuple(n for n, p in current().patterns.items() if p.report)


def failable() -> tuple[str, ...]:
    """The classes `fail_on` and `baseline` may name in this record: the
    built-in ones and its pattern-backed ones."""
    return FAILABLE + reported_patterns() + extensions.classes()


def mutable() -> tuple[str, ...]:
    """The classes `mute` may name in this record."""
    return MUTABLE + reported_patterns() + extensions.classes()


def unlinked_site() -> list[str]:
    """A record that publishes a site whose README never names it.

    `luria site` has always known where the record lands — `base_url` derives
    from `issue_url` — and nothing wrote it where a reader of the repository
    front page would look. An absence that reads exactly like a success is
    the case DP-15 exists for, and this is the signal.

    Satisfied by the URL appearing anywhere in the README, prose link
    included: the finding is "your front page does not point at the site you
    publish", not "you must use our marker".

    Scoped by `site.publish`, which defaults true: `base_url` derives
    for every GitHub project whether or not one is deployed, so a record that
    lives only in its repository says `publish = false` and the guard goes
    quiet — a guard opts out rather than being argued with (DP-10)."""
    from . import readme
    cfg = current()
    if not (cfg.site.publish and cfg.site.base_url):
        return []
    path = readme.path()
    if not path.exists():
        return []
    if cfg.site.base_url in path.read_text(encoding="utf-8"):
        return []
    return [f"README.md never names {cfg.site.base_url}, where `luria site` "
            f"publishes this record — add a `{readme.markers('site')[0]}` / "
            f"`{readme.markers('site')[1]}` region for `luria index` to fill, "
            f"or write the link yourself"]


def undescribed_schemes() -> list[str]:
    """Schemes that declare neither `title` nor `blurb`.

    `docs/record.md` says what each family is for only where the config
    says it (#279), and leaves a scheme that says nothing out of that
    section. Leaving it out is right for the document, which describes the
    record and does not lecture it. But the absence then reads exactly like
    a record with nothing to say (DP-15), so the signal comes here, where
    every other missing piece is reported. Warn-first like every class:
    `lint.mute` hears no more of it, and `fail_on` makes it a gate."""
    cfg = current()
    bare = [p for p, s in cfg.schemes.items() if not (s.title or s.blurb)]
    if not bare:
        return []
    return [f"{', '.join(bare)} declare{'s' if len(bare) == 1 else ''} no "
            f"`title` or `blurb`, so {cfg.rel(cfg.record_doc)} cannot say "
            "what the family is for — add them under `schemes.X` in "
            "luria.yaml"]


def spent_upgrades() -> list[str]:
    """Upgrades this record has already run.

    A one-shot upgrade is temporary by construction, and the thing that
    makes it *stay* temporary is being asked about. Once every record has
    run one it is dead code that still has to be read, tested and
    explained — so a record that no longer needs it says so, the way
    `stale-directives` reports a directive that no longer suppresses
    anything. One user's record saying it is not proof every record has,
    which is why the row says "once every record has" rather than "now"."""
    from . import upgrade
    # Only the record that ships the upgrade can act on this: the remedy is
    # deleting it from luria. Every other record — one born on the current
    # format above all — was told it no longer needed an upgrade it never
    # needed, a finding its owner could do nothing about (#331).
    if not Path(upgrade.__file__).resolve().is_relative_to(
            current().root.resolve()):
        return []
    out = []
    for name, entry in upgrade.SUNSET.items():
        if not upgrade.pending(name, current().root):
            out.append(f"`luria upgrade {name}` has nothing left to do "
                       f"here — remove it at {entry.sunset}")
    return out


# The classes a quick lint keeps. Each finding sits at one citing site and
# depends on that file and the documents it names, nothing further: one hop
# (ADR-tmphxsth).
LOOKUP_CLASSES = ("retired-citations", "unresolved-codes",
                  "foreign-temp-codes")


def status_sections(rendered: dict[Path, str] | None = None,
                    quick: bool = False
                    ) -> list[tuple[str, str, list[str]]]:
    """Every status finding, as (class, headline, detail lines) — computed
    once, so the warning path and the `fail_on` path cannot disagree.
    `rendered` is the view tree the lint already built, so a view is not
    rendered a second time to learn what it read. `quick` stops after the
    `LOOKUP_CLASSES`."""
    docs = ref_status.load_docs()
    # `scan()`, not `scan(docs=docs)`, for the reason `reports.reference_status`
    # gives: the same corpus either way, and only the bare call is served
    # from the cache the report render has already filled.
    result = ref_status.scan()
    sections: list[tuple[str, str, list[str]]] = []

    lines = ref_status.summary_lines(result, docs, sites=True)
    if lines:
        sections.append((
            "retired-citations",
            f"{len(lines)} warning(s) — retired documents cited "
            "unacknowledged from current docs/code (`inactive-ok:` at a "
            "site acknowledges it)", lines))

    # A code that resolves to nothing is a reference the reader can't follow
    # and the fixer can't link — until this existed it was silently dropped.
    loose = ref_status.dangling_lines(result, docs, sites=True)
    if loose:
        sections.append((
            "unresolved-codes",
            f"{len(loose)} code(s) resolve to no document "
            "(`unresolved-ok:` for the deliberate ones)", loose))

    # The same rows, partitioned off because they read differently and have a
    # deadline: a temporary code nothing here mints belongs to another open
    # branch, and resolves fine until that branch merges and numbers it (#309).
    # `concretize --check` guards the trunk; this is the branch-side guard, and
    # `legacy-spellings` is what reports the same defect once it is too late.
    foreign = ref_status.foreign_temp_lines(result, docs, sites=True)
    if foreign:
        sections.append((
            "foreign-temp-codes",
            f"{len(foreign)} temporary code(s) no document here mints — "
            "another contribution's, or a typo; wait for it to merge or stop "
            "citing it (`unresolved-ok:` for an illustrative one)", foreign))

    if quick:
        return sections

    if lines := cite_target_lines():
        sections.append((
            "unresolved-citations",
            f"{len(lines)} scheme(s) cite a page this record does not "
            "publish — every citation of their codes leaves the site", lines))

    # A temporary code in a workflow file is one the generation job cannot
    # rewrite on the workflow's own token; a project on that token names the
    # class in `fail_on`, one whose job pushes with workflow write leaves it.
    sites = workflow_temp_code_lines()
    if sites:
        sections.append((
            "workflow-temp-codes",
            f"{len(sites)} temporary code(s) cited from a workflow file — the "
            "workflow's own token cannot push the rewrite once the decision "
            "is numbered; cite the number when it has one, say it in prose, "
            "or give the generation job a token with workflow write and "
            "leave this class unenforced", sites))

    # A whole file opting out of reference checking is legitimate and blunt
    # (#37) — blunt enough that the count surfaces even though nothing here
    # can act on it: an exemption nobody sees is how a report stops being a
    # complete account.
    # The site the record publishes, named nowhere a reader of the front page
    # would look. An absence that reads exactly like a success (DP-15), and
    # the one thing here whose fix is a paste rather than an edit to the
    # record.
    if unlinked := unlinked_site():
        sections.append((
            "unlinked-site",
            "the published site is not linked from the README",
            unlinked))

    # A scheme that never says what its family is for. The record document
    # leaves it out rather than print a heading over nothing, so the absence
    # is reported here instead (DP-15).
    if undescribed := undescribed_schemes():
        sections.append((
            "undescribed-schemes",
            "a scheme does not say what its family is for",
            undescribed))

    if result.unlinted:
        sections.append((
            "unlinted-files",
            f"{len(result.unlinted)} file(s) opt out of reference checking "
            "(`unlinted-file:` — listed in the reference report)",
            [str(current().rel(p)) for p in sorted(result.unlinted)]))

    # A hand-written URL where one would be constructed is legitimate — and
    # frozen at writing time, so the deliberate ones are acknowledged
    # (`url-ok:`) and the rest are listed.
    hand, stale_urls = remotes.hand_links()
    if hand:
        sections.append((
            "hand-written-urls",
            f"{len(hand)} link(s) hand-written where a URL would be "
            "constructed (`url-ok:` acknowledges a deliberate one)", hand))

    # A pinned remote document whose content moved on since a human endorsed
    # it (#135). The observation is committed state (`luria remotes --refresh`
    # writes it), so the comparison here is offline like every other check —
    # and re-endorsing IS the acknowledgement, so no comment directive exists
    # for this class: the remedy updates the lockfile, not the prose.
    drifted = pins.drift_lines()
    if drifted:
        sections.append((
            "remote-drift",
            f"{len(drifted)} content pin(s) out of step — upstream changed "
            "since endorsement, or the pin outlived its citations "
            "(`luria remotes --pin` re-endorses or prunes)", drifted))

    # A relative target that resolves to nothing from where the prose renders.
    # The code checks above cannot see it: they verify that `ADR-035` names a
    # document, not that the path someone typed around it goes anywhere (#100).
    dead, stale_targets = link_targets.broken()
    if dead:
        sections.append((
            "broken-targets",
            f"{len(dead)} relative link target(s) resolve to nothing from "
            "where the prose renders (`luria link --fix` spells code targets; "
            "`target-ok:` acknowledges a deliberate one)", dead))

    # What the components this record opts into found (ADR-164). Core
    # does not know their classes; it gives them the same seat its own have.
    found_by_extensions = extensions.reports()
    for report in found_by_extensions:
        sections.extend(report.sections)

    # A status field where every record agrees is indistinguishable from no
    # status field — and `active` is what `retired-citations` reads, so the
    # build is green because nothing is being judged rather than because
    # nothing is wrong (#104).
    uniform = statuses.uniform_rows()
    if uniform:
        sections.append((
            "inert-status",
            f"{len(uniform)} scheme(s) file effectively every record at one "
            "status, so the field is predictable without reading it and the "
            "citation checks have almost nothing to fire on", uniform))

    # Schemes whose uniformity a human has vouched for with `uniform_ok`. The
    # fact is unchanged — nothing there is being judged — so it is still
    # reported, as a note carrying its reason rather than as a finding. Same
    # bargain `inactive-ok:` strikes at a citation site, and the class is
    # deliberately absent from FAILABLE: a project cannot promote its own
    # acknowledgement to a failure.
    if acknowledged := statuses.acknowledged_rows():
        sections.append((
            "acknowledged-uniformity",
            f"{len(acknowledged)} scheme(s) uniform by declaration "
            "(`uniform_ok` in luria.yaml)", acknowledged))

    # A citation still spelled with a concretized code's old temporary name
    # (ADR-040, ADR-049). The in-tree steady state is zero — the
    # concretizer's sweep is full — so a row here means an in-flight branch
    # merged after a concretization pass, and the remedy is mechanical.
    legacy = doc_refs.legacy_spellings()
    if legacy:
        sections.append((
            "legacy-spellings",
            f"{len(legacy)} citation(s) in a concretized code's old spelling "
            "(`luria repair` upgrades them; one quoted in a code span or a "
            "fenced block stays quoted)", legacy))

    # A code a line wrap split at its hyphen: invisible to every other scan,
    # so never linked, checked or renumbered. Rejoined only when the joined
    # code names a document, so a hyphenated word ending a line is left.
    split = doc_refs.split_codes()
    if split:
        sections.append((
            "split-codes",
            f"{len(split)} code(s) split across a line at the hyphen "
            "(`luria repair` rejoins them)", split))

    # A title in a scheme that claims to transfer, spelled in this project's
    # own nouns. Absent entirely unless the project supplies a vocabulary AND
    # marks a scheme `titles_generalize` — luria ships neither.
    narrow = narrow_titles.rows()
    if narrow:
        sections.append((
            "narrow-titles",
            f"{len(narrow)} title(s) name a project noun in a scheme whose "
            "documents claim to transfer (`broad-ok:` acknowledges another "
            "sense)", narrow))

    # A declared sequence contradicting itself: a succession that loops, or
    # a comparison one side declares and the other does not. Both are
    # structural, so neither needs an acknowledgement — there is no reading
    # under which either is what the author meant.
    # A view carrying a retired document's text into its output
    # (ADR-130). The citation scan cannot see it: the output is
    # generated, so it is excluded and nobody could annotate it there. The
    # render knows which template line read what, so the site is that line.
    from . import view_reads
    transcluded = view_reads.retired_rows(rendered)
    if transcluded:
        sections.append((
            "retired-transclusions",
            f"{len(transcluded)} template site(s) transclude a retired "
            "document into a view (`inactive-ok:` in a template comment at "
            "the site acknowledges it)", transcluded))

    # A pinned view whose pin no longer holds (ADR-130): the record
    # moved under a published output, or the output was edited by hand.
    from . import view_pins
    drifted = view_pins.drift_rows()
    if drifted:
        sections.append((
            "view-drift",
            f"{len(drifted)} pinned view(s) no longer match what was "
            "endorsed", drifted))

    broken = chains.rows()
    if broken:
        sections.append((
            "broken-chains",
            f"{len(broken)} succession(s) loop — a step that comes before "
            "itself, so the sequence has no earliest member", broken))

    # A symmetric relation, or a pair declaring no direction, is one fact
    # written in two places. One place holding it is not a disagreement to
    # adjudicate, it is a write nobody has made yet — hence the fixer in the
    # wording. A directed pair is never one-sided: its derived side is
    # computed, not stored.
    lopsided = relations.rows()
    if lopsided:
        sections.append((
            "one-sided-relations",
            f"{len(lopsided)} symmetric or undirected relation(s) are held "
            "by one side only (`luria link --fix` writes the other)",
            lopsided))

    # A directed pair stores its primary side alone; an entry written on the
    # derived side is a source repair waiting for `luria repair`, or one it
    # refuses and says why.
    filed = relations.derived_rows()
    if filed:
        sections.append((
            "derived-relations",
            f"{len(filed)} relation(s) filed on the derived side of a "
            "directed pair (`luria repair` moves them to the primary side)",
            filed))

    # The old shape, still honoured: a pair with no direction stores both
    # sides. A disclosure, so a project knows the derivation is available.
    loose_pairs = relations.undirected_rows()
    if loose_pairs:
        sections.append((
            "undirected-relations",
            f"{len(loose_pairs)} converse pair(s) declare no derived side, so "
            "both sides are stored (mark one `derived: true`)", loose_pairs))

    # One field, several schemes, more than one relation (#423). Opt-in:
    # nothing here unless `lint.divergent_relations` is set.
    split = relations.divergent_rows()
    if split:
        sections.append((
            "divergent-relations",
            f"{len(split)} reference field(s) declared as different relations "
            "on different schemes, or acknowledged and no longer different",
            split))

    # A relation stated in prose and one stated in frontmatter are the same
    # fact (#333). Two of the four ways they part are mechanical — the fixer
    # is in the wording — and the other two are not: prose explaining a
    # relation is a person's to write, and a statement the record cannot
    # hold as written is a person's to correct.
    stated = annotations.survey()
    for name, found, headline in (
            ("unrecorded-relations", stated.unrecorded,
             "relation(s) stated in prose are missing from frontmatter "
             "(`luria link --fix` writes them)"),
            ("unannotated-relations", stated.unannotated,
             "citation(s) of an explained relation have no statement of it "
             "(`luria link --fix` writes one)"),
            ("unexplained-relations", stated.unexplained,
             "relation(s) declared `explain:` are explained nowhere in the "
             "body (a statement's `— reason` counts)"),
            ("bad-annotations", stated.bad,
             "relation statement(s) the record cannot hold as written")):
        if found:
            sections.append((name, f"{len(found)} {headline}", sorted(found)))

    # A relation that declares an `invariant:` asserts the two ends have
    # something in common. Where neither holds a value the other does, the
    # record has made the assertion and not said what it means. Two classes,
    # because the two findings are not the same strength (#311) — and classes
    # at all, because until now this was a report the dials could not reach,
    # which made an `invariant:` declarable only over a corpus already at
    # zero. `lint.baseline` is how a project declares one over a residue.
    unbound_edges, unbound_paths = invariants.lines()
    if unbound_edges:
        sections.append((
            "unbound-relations",
            f"{len(unbound_edges)} relation(s) assert an invariant neither "
            "end holds — either the field is missing a value that is true, "
            "or the relation is wrong (`luria reports` for the table)",
            unbound_edges))
    if unbound_paths:
        sections.append((
            "unbound-lines",
            f"{len(unbound_paths)} sequence(s) share no value across every "
            "member, though each step may — the weaker signal, to read whole "
            "before acting on", unbound_paths))

    # A scheme's form against the scheme's contract. The template is exempt
    # from every document check, so this is the only pass that reads it —
    # and it is the file every document is a copy of, which is why a drift
    # here is reported once and shows up as nothing at all downstream.
    drift = templates.rows()
    if drift:
        sections.append((
            "template-drift",
            f"{len(drift)} scaffolded field(s) contradict the scheme's own "
            "contract (a document copied from the form starts in the wrong "
            "shape)", drift))

    spent = spent_upgrades()
    if spent:
        sections.append((
            "spent-upgrades",
            f"{len(spent)} one-shot upgrade(s) this record no longer needs",
            spent))

    # A record's own shapes, one class per pattern declared `report: true`:
    # the blind spots a release of luria cannot know about, stated as
    # configuration (`pattern_report.py`).
    from . import pattern_report
    shaped = pattern_report.findings()
    for name in reported_patterns():
        if found := shaped.rows.get(name):
            sections.append((name, pattern_report.headline(name, len(found)),
                             found))

    # What rests on an undecided document, and acknowledgements of a retired
    # premise that never come due — both only where `reliance:` names the
    # fields that carry dependence (`reliance.py`).
    from . import reliance
    pending_rows = adr_pending.pending()
    if heavy := reliance.load_bearing_rows(pending_rows):
        sections.append((
            "load-bearing",
            f"{len(heavy)} undecided document(s) with at least "
            f"{current().load_bearing} transitive dependents (`luria reports` "
            "ranks the rest)", heavy))
    if unbounded := reliance.unbounded_rows():
        sections.append((
            "unbounded-acknowledgements",
            f"{len(unbounded)} acknowledgement(s) of a retired premise carry "
            "no `until` — a dependence on a retired document is a question "
            "with a date", unbounded))

    # A directive that silently does nothing is worse than no directive.
    stale = ref_status.stale_annotations(result, docs) + stale_urls \
        + stale_targets + pins.flag_problems() + shaped.stale \
        + [line for r in found_by_extensions for line in r.stale]
    for path in doc_refs.doc_files():
        stale += doc_refs.directive_problems(path, path.read_text(encoding="utf-8"))
    if stale:
        sections.append((
            "stale-directives",
            f"{len(stale)} directive(s) no longer apply", sorted(stale)))

    gone = expired_directives()
    if gone:
        sections.append((
            "expired-directives",
            f"{len(gone)} acknowledgement(s) have expired", gone))

    # One line, not the table: the point is that the number is never zero
    # silently. `luria reports` ranks them by age and citation count.
    rows = pending_rows
    if rows:
        sections.append((
            "pending-documents",
            adr_pending.headline(rows, dt.date.today(), current().stale_days)
            + " (`luria reports` for the table)", []))
    return sections


def expired_directives(as_of: dt.date | None = None) -> list[str]:
    """Acknowledgements whose `until <date>` has passed (#58).

    They have already stopped suppressing anything — `directives.find` drops
    them — so this is not the enforcement, it is the explanation. Without it a
    check simply starts failing again with the acknowledgement still sitting
    above it, and the author has to work out that the date is why.

    Reported apart from "no longer apply", because they are different facts. A
    stale acknowledgement means the subject moved under it: the document went
    Active, the reference was deleted. An expired one did its job and ran out
    of the time its author gave it, which is the outcome `until` was written to
    produce."""
    out = []
    for path in ref_status.scanned_files():
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):        # pragma: no cover
            continue
        for d in directives.find_expired(path, text, as_of=as_of):
            named = ", ".join(d.args) or d.name
            because = f" — {d.reason}" if d.reason else ""
            out.append(f"{current().rel(path)}:{d.line}: "
                       f"`{d.name}: {named}` expired {d.expires}{because}")
    return sorted(out)


def report_warnings(errors: list[str],
                    rendered: dict[Path, str] | None = None,
                    quick: bool = False) -> None:
    """Status findings: warnings by default, failures on request (ADR-035).

    Citing a retired document is often correct — a `Rejected` decision exists
    to be pointed at — so by default every class here is reported and none
    fails the build. A project that wants a class *enforced* names it in
    `lint.fail_on`, and its unacknowledged rows become violations;
    the acknowledgement directives keep working either way."""
    fail = set(current().fail_on)
    # A class an extension says fails on its own setting, without `fail_on`
    # naming it, e.g. `luria-sources` under `network: require`, where a green
    # build has to mean the references were checked.
    # A quick lint runs no extension, so it enforces none of their classes.
    required = {} if quick else {cls: why for r in extensions.reports()
                                 for cls, why in r.required.items()}
    fail |= set(required)
    # A component the record asked for and this environment lacks: its
    # checks did not run, so the build must not read as though they passed.
    errors.extend(extensions.missing())
    known, quiet = failable(), mutable()
    for name in sorted(fail - set(known)):
        # A dial set to a notch that doesn't exist must not silently enforce
        # nothing (DP-1).
        errors.append(f"luria.yaml: `fail_on` names {name!r}, which is no "
                      f"warning class (known: {', '.join(known)})")

    # A class the project has decided it does not want reported at all.
    # `fail_on` changes a finding's consequence; `mute` removes it from the
    # report. Muting is blunter than the acknowledgement directives on
    # purpose: those carry a reason at the citing site, which is the right
    # shape when the finding is about a document, and the wrong shape when a
    # project has simply decided a whole check is not useful to it.
    mute = set(current().mute)
    for name in sorted(mute - set(quiet)):
        # Same rule as `fail_on`: a dial set to a notch that does not exist
        # must say so rather than silently do nothing (DP-1).
        errors.append(f"luria.yaml: `mute` names {name!r}, which is no "
                      f"mutable warning class (known: {', '.join(quiet)})")
    # Same contract as the two dials above: a notch that does not exist must
    # say so rather than silently hold no line (DP-1).
    base = current().baseline
    for name in sorted(set(base) - set(known)):
        errors.append(f"luria.yaml: `baseline` names {name!r}, which is no "
                      f"warning class (known: {', '.join(known)})")
    for name in sorted(set(base) & mute):
        # A held line nobody is allowed to see cannot be checked by the person
        # the report is for, and the number would decay unread.
        errors.append(f"luria.yaml: {name!r} is named in both `baseline` and "
                      "`mute` — a class cannot be held to a count and hidden")
    for name in sorted(set(base) & fail):
        # `fail_on` is baseline 0 stated another way. Both set is not a
        # precedence question: one of the two numbers is a lie.
        errors.append(f"luria.yaml: {name!r} is named in both `baseline` and "
                      f"`fail_on` — `fail_on` already means a baseline of 0, "
                      f"and `baseline` says {base[name]}")
    for name in sorted(base):
        if base[name] < 0:
            errors.append(f"luria.yaml: `baseline` gives {name!r} a count of "
                          f"{base[name]}; a standing count cannot be negative")
    # A misconfigured entry is reported once, above, and then ignored: gating a
    # class against a number that is not a number would bury the one message
    # the reader can act on under every row of the class it mis-describes.
    base = {k: v for k, v in base.items()
            if k in known and v >= 0 and k not in mute and k not in fail}

    for name in sorted(mute & fail):
        # Not a precedence question. A project cannot both enforce a check
        # and refuse to hear it, and guessing which it meant would make one
        # of the two settings a lie.
        errors.append(f"luria.yaml: {name!r} is named in both `fail_on` and "
                      "`mute` — a class cannot be both enforced and hidden")

    # A class with no findings yields no section, so a baseline it has already
    # met would otherwise go unmentioned forever — the one state where the
    # number is certainly stale is the one nothing would have reported.
    sections = status_sections(rendered, quick=quick)
    seen = {name for name, _, _ in sections}
    # A quick lint computed only the lookup classes, so only for those can
    # an absent section mean the class is clear.
    asked = set(LOOKUP_CLASSES) if quick else set(base)
    for name in sorted(set(base) & asked - seen - mute - fail):
        print(f"luria: {name}: 0 against a `baseline` of {base[name]} — the "
              f"class is clear, remove it from luria.yaml", file=sys.stderr)

    for name, headline, lines in sections:
        if name in mute and name not in fail:
            continue
        if name in fail:
            # Name the dial that actually did it: an extension's setting can
            # promote a class on its own, and blaming `fail_on` would send a
            # reader to a list their project never wrote.
            why = (required[name]
                   if name in required and name not in set(current().fail_on)
                   else f"`fail_on` names {name!r}")
            errors.append(f"{headline} — failing: {why} in luria.yaml")
            errors.extend(lines)
        elif name in base:
            # Held to a number. Above it, only the excess is the finding: the
            # rows themselves are still printed, because which ones are new is
            # not knowable from a count and the reader needs the whole list to
            # find out.
            allowed, found = base[name], len(lines)
            if found > allowed:
                errors.append(
                    f"{headline} — {found} found against a `baseline` of "
                    f"{allowed} in luria.yaml: {found - allowed} over")
                errors.extend(lines)
            else:
                print(f"luria: {headline}", file=sys.stderr)
                for line in lines:
                    print(f"  {line}", file=sys.stderr)
                if found < allowed:
                    # Good news, and the only place it will ever be said. A
                    # baseline that nobody lowers is a ratchet pointing the
                    # wrong way.
                    print(f"luria: {name}: {found} against a `baseline` of "
                          f"{allowed} — lower it in luria.yaml", file=sys.stderr)
        else:
            print(f"luria: {headline}", file=sys.stderr)
            for line in lines:
                print(f"  {line}", file=sys.stderr)


# What `--quick` leaves out, named in its verdict so a quick pass cannot be
# read as a full one (DP-015): rendering, and every status class that reads
# more than one hop from the citing file.
QUICK_SKIPS = ("view rendering (template errors, stray files in view "
               "directories, fragment links into views)",
               "every status warning but retired-citations, "
               "unresolved-codes and foreign-temp-codes, extensions' "
               "included")


def run(quick: bool = False) -> None:
    """Check the record; exits 1 with one line per violation.

    `--quick` runs the checks that read one document at a time and the
    one-hop lookups (`LOOKUP_CLASSES`), and skips what reads further
    (`QUICK_SKIPS`): the cheap check for
    every commit, where the full lint gates the merge. When each runs is
    the workflow's to say (DP-019).

    One pass (`read_pass`): the lint writes no source, and its checks,
    reports and status sections each loaded the schemes they read — 178
    loads of nucleation's, where one per scheme answers them all."""
    from .read_pass import one_pass
    with one_pass():
        errors = _findings(quick)
    if errors:
        print(f"luria: {len(errors)} violation(s)", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        raise SystemExit(1)
    if quick:
        print("luria: quick lint clean — not checked: "
              + "; ".join(QUICK_SKIPS)
              + ". Run `luria lint` before merging.")
        return
    print("luria: docs lint clean")


def _findings(quick: bool = False) -> list[str]:
    errors: list[str] = []
    check_docs_index(errors)
    check_frontmatter(errors)
    check_form_text(errors)
    check_status_vocabulary(errors)
    check_reserved_prefix(errors)
    check_contracts(errors)
    # One render, two readers. `check_view_dirs` compares the committed tree
    # against what the generator would write, and `check_anchors` reads links
    # out of the same pages — and each used to render it for itself, so a lint
    # rendered every view of every nested record (ADR-078) twice, re-scanning
    # every corpus for the reports in each pass. Both have taken a `rendered`
    # argument since they were written; nothing had ever passed one.
    rendered = None if quick else builder.outputs(skip_broken_views=True)
    if not quick:
        check_views(errors, rendered)
        check_view_dirs(errors, rendered)
    check_numbers(errors)
    check_alias_collisions(errors)
    check_unique_fields(errors)
    check_journals(errors)
    check_version_history(errors)
    check_bare_refs(errors)
    check_wikilinks(errors)
    if not quick:
        check_anchors(errors, rendered)
    report_warnings(errors, rendered, quick=quick)
    return errors


if __name__ == "__main__":
    import fire
    fire.Fire(run)
