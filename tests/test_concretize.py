"""Merge-allocated schemes: temporary codes, concretization, aliases (ADR-049).

Every test here runs the loop an adopter runs: mint on a branch, cite while
the context is loaded, concretize where merges serialize, and keep the old
name resolving forever. The fixture builds a real record and drives the real
commands — the pattern ADR-045 established, because the first hand-fired run
of this machinery found a crash (`render_categories` formatting a number that
temp docs don't have) that no unit test of the minter would have seen.
"""

# unresolved-ok-file: ADR-000, ADR-tmpab123, ADR-tmpxxxxx — the first is the
# string `[ADR-0`, which the reference scanner reads as a code; the second is a
# fixture tail, and the third a placeholder in a docstring
from _config import merged
import re
import subprocess
from pathlib import Path

import pytest

from luria import concretize, config, doc_refs, lint, new, repair

TOML = """
issue_url: https://example.test/issues/{n}
schemes:
  ADR:
    dir: record/decisions.d
    allocate: merge
"""


@pytest.fixture
def merge_project(tmp_path, monkeypatch):
    """A record whose ADR scheme allocates at merge, with two temporary
    documents that cite each other — one bare, one wikilinked."""
    (tmp_path / "luria.yaml").write_text(merged(TOML))
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "README.md").write_text(
        "# Docs\n\n- [Decisions](decisions/README.md)\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()

    first = new.new_entry("adr", {"title": "First decision"}, None)
    second = new.new_entry("adr", {"title": "Second decision"}, None)
    a, b = first.stem, second.stem
    first.write_text(first.read_text() + f"\nPaired with [[{b}]].\n")
    second.write_text(second.read_text() + f"\nBuilds on {a}.\n")
    subprocess.run(["git", "init", "-q", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                    "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "-qm", "seed"], cwd=tmp_path, check=True)
    return tmp_path, first, second


def lint_errors() -> list[str]:
    errors: list[str] = []
    lint.check_frontmatter(errors)
    lint.check_bare_refs(errors)
    lint.check_wikilinks(errors)
    return errors


def test_prose_that_merely_resembles_a_code_is_not_a_reference(merge_project):
    """The sentinel is also a false-positive guard: the first temp shape
    (any six alphanumerics starting with a letter) read "the ADR-review
    process" as a temporary reference, because `review` is six letters."""
    _, first, _ = merge_project
    assert doc_refs.find_refs("the ADR-review process", first) == []
    assert doc_refs.find_refs("see ADR-tmpab123 here", first), \
        "…while a real sentinel-shaped code is found"


def test_a_minted_code_can_never_be_read_as_a_number(merge_project):
    _, first, second = merge_project
    scheme = config.current().schemes["ADR"]
    for path in (first, second):
        tail = scheme.temp_of(path)
        assert re.fullmatch(r"tmp[a-z0-9]{5}", tail), \
            "the sentinel is spelled out — provisional at a glance (ADR-049)"
        assert scheme.number_of(path) is None, "the patterns are disjoint"


def test_temp_documents_are_first_class_on_the_branch(merge_project):
    """Linted, and their citations demanded and linkable — the whole point
    is that a branch can write against the document it just filed."""
    root, first, second = merge_project
    errors = lint_errors()
    assert any(f"{first.stem} is not a link" in e for e in errors), \
        "a bare temp reference is demanded like any other"

    linked, count = doc_refs.linkify(second.read_text(), second)
    assert count == 1
    assert f"[{first.stem}]({first.name})" in linked


def test_concretize_assigns_renames_rewrites_and_aliases(merge_project):
    root, first, second = merge_project
    a, b = first.stem, second.stem
    doc_refs_fixed = doc_refs.linkify(second.read_text(), second)[0]
    second.write_text(doc_refs_fixed)

    concretize.run()

    scheme = config.current().schemes["ADR"]
    docs = scheme.documents()
    assert sorted(docs) == [1, 2], "sequential numbers, no temp files left"
    assert scheme.temp_documents() == {}

    # References rewritten to the real codes, targets included.
    texts = {n: p.read_text() for n, p in docs.items()}
    by_title = {("First" if "First" in t else "Second"): (n, t)
                for n, t in texts.items()}
    n_first, t_first = by_title["First"]
    n_second, t_second = by_title["Second"]
    assert f"[ADR-{n_first:03d}](ADR-{n_first:03d}.md)" in t_second
    assert a not in t_second, "no temporary code survives outside formerly:"

    # The temporary code is recorded as an alias on its own document only.
    assert re.search(rf"^formerly:\n- {a}$", t_first, flags=re.MULTILINE)


def test_an_aliased_code_resolves_forever(merge_project):
    """The citation the rewriter can't reach — a PR thread, a commit message
    — must keep resolving after concretization: an old name, never a dead
    one."""
    root, first, _ = merge_project
    a = first.stem
    concretize.run()

    elsewhere = root / "docs" / "README.md"
    linked, count = doc_refs.linkify(f"As {a} said.", elsewhere)
    assert count == 1 and "record/decisions.d/ADR-" in linked
    wiki, count = doc_refs.linkify(f"And [[{a}]] too.", elsewhere)
    assert count == 1 and "record/decisions.d/ADR-" in wiki


def test_check_guards_the_trunk(merge_project):
    """A temporary code on main is always wrong and mechanically fixable, so
    it fails — ADR-035's bar for a failing check."""
    with pytest.raises(SystemExit):
        concretize.run(check=True)
    concretize.run()
    concretize.run(check=True)          # clean now: must not raise


def test_concretize_rewrites_history_too(merge_project):
    """The sweep is full — journals included (ADR-040's second commitment,
    adopted by ADR-049 on review): "temporary" is relative to the record, so
    wherever the tree can be rewritten to the canonical ID, it is. After a
    run exactly one spelling of each code exists in the tree; git guards
    what was actually written, and the alias serves the citations that live
    outside the tree."""
    root, first, _ = merge_project
    a = first.stem
    (root / "luria.yaml").write_text(merged(TOML, {
        "journals": {"devlog": {"dir": "record/devlog.d",
                                "output": "docs/devlog"}}}))
    config.reset()
    entry = root / "record" / "devlog.d" / "2026" / "01" / "02" / "030405.md"
    entry.parent.mkdir(parents=True)
    entry.write_text(f"---\ntitle: 'A day'\ncreated: '2026-01-02T03:04:05'\n"
                     f"---\n\nToday we filed {a}.\n")

    concretize.run()
    text = entry.read_text()
    assert a not in text, "history is swept to the canonical spelling"
    assert "Today we filed ADR-" in text


def test_a_scheme_that_names_no_mode_allocates_at_merge(project):
    cfg = project / "luria.yaml"
    cfg.write_text(cfg.read_text().replace("allocate: filing", ""))
    config.reset()
    path = new.new_entry("adr", {"title": "Numbered later"}, None)
    assert re.fullmatch(r"ADR-tmp[0-9a-z]{5}\.md", path.name)
    assert "\nnumber:" not in path.read_text()


def test_filing_allocation_numbers_at_creation(project):
    """The other dial: a scheme with `allocate: filing` numbers on the spot."""
    (project / "record" / "decisions.d").mkdir(parents=True, exist_ok=True)
    path = new.new_entry("adr", {"title": "Numbered on the spot"}, None)
    assert path.name == "ADR-001.md"


# --- legacy spellings: the rung-1 warning class (ADR-040) ----------------

def test_a_legacy_spelling_is_reported_and_upgraded(merge_project):
    """An in-flight branch merges after a concretization pass, still citing
    the old temporary name. The warning names it with its remedy, and the
    fixer upgrades the *spelling* to the canonical code rather than
    engraving the old name into a fresh link."""
    root, first, _ = merge_project
    a = first.stem
    concretize.run()

    straggler = root / "CONTRIBUTING.md"
    straggler.write_text(f"# Late branch\n\nPer {a}, we chose this.\n")

    rows = doc_refs.legacy_spellings()
    assert len(rows) == 1 and a in rows[0] and "→ ADR-" in rows[0]

    linked, count = doc_refs.linkify(straggler.read_text(), straggler)
    assert count == 1
    assert a not in linked, "the spelling is upgraded, not preserved"
    assert "[ADR-0" in linked

    straggler.write_text(linked)
    assert doc_refs.legacy_spellings() == [], "fixed means gone"


def test_a_live_temp_code_is_not_a_legacy_spelling(merge_project):
    """Before concretization, temporary codes are the branch's normal state —
    the warning is for spellings a sweep has already retired."""
    assert doc_refs.legacy_spellings() == []


def test_the_warning_is_promotable(merge_project, monkeypatch):
    """`legacy-spellings` rides the ADR-035 ladder like every other class."""
    root, first, _ = merge_project
    concretize.run()
    (root / "CONTRIBUTING.md").write_text(
        f"# Late\n\nPer {first.stem}.\n")
    assert any(cls == "legacy-spellings" for cls, _, _ in
               lint.status_sections())


# --- upgrading them: the remedy the report names (#310, #312) ------------

def test_the_two_shapes_link_fix_cannot_reach_are_upgraded(merge_project):
    """`link --fix` clears the bare form and is designed to leave a link and a
    code span alone (#310), so the finding named a command that could not
    clear most of what it reported. The bare form and the link form are both
    taken here — a link pointing at `ADR-tmpxxxxx.md` is broken, and a label
    spelling a retired name says something untrue."""
    root, first, _ = merge_project
    a = first.stem
    concretize.run()

    straggler = root / "CONTRIBUTING.md"
    straggler.write_text(
        f"# Late branch\n\n"
        f"Bare: per {a}, we chose this.\n\n"
        f"Both: [{a}]({a}.md). Target only: [the first](sub/{a}.md).\n")

    assert doc_refs.upgrade_legacy_spellings() == [straggler]
    text = straggler.read_text()
    assert a not in text
    assert text.count("ADR-0") == 4, "every occurrence, none doubled"
    assert "](sub/ADR-0" in text, "a target is a citation even under a label"
    assert doc_refs.legacy_spellings() == []


def test_a_quoted_spelling_stays_quoted(merge_project):
    """The exception, which was implemented the other way first and refuted on
    the first live run. `concretize._rewrite_files` is a plain `str.replace`
    and does flatten a code span, which looked like a decisive argument for
    matching it — until this repository's own CHANGELOG turned up the sentence
    *"ADR-111 landed on main as a live `ADR-tmpxxxxx`"*, which is **about** the
    old spelling. Upgrading it would make it false. A quotation is the one
    reading a bare code and a link do not have."""
    root, first, _ = merge_project
    a = first.stem
    concretize.run()

    quoted = root / "CONTRIBUTING.md"
    quoted.write_text(f"# Late\n\nIt landed as a live `{a}`.\n\n"
                      f"```\nsee {a}\n```\n")

    assert doc_refs.upgrade_legacy_spellings() == []
    assert quoted.read_text().count(a) == 2, "both quotations survive"
    assert len(doc_refs.legacy_spellings()) == 2, \
        "and stay reported, with no remedy — the case for `legacy-ok:` (#314)"


def test_a_formerly_block_keeps_its_old_spelling(merge_project):
    """The one exception both commands make, and the one that is load-bearing:
    `formerly:` is the alias record, not a citation. Rewriting it would
    replace a document's memory of what it used to be called with what it is
    called now — destroying the provenance the field exists to hold, and the
    alias every outside citation resolves through."""
    root, first, _ = merge_project
    a = first.stem
    concretize.run()
    concretized = next(p for p in (root / "record" / "decisions.d").glob("*.md")
                       if f"- {a}" in p.read_text())

    doc_refs.upgrade_legacy_spellings()
    assert f"- {a}" in concretized.read_text(), "the alias survives the fixer"
    assert doc_refs.legacy_spellings() == [], "as it is not a row to begin with"


def test_a_live_temp_code_is_never_upgraded(merge_project):
    """Before concretization a temporary code is the branch's normal state and
    resolves to a document that exists. Nothing to upgrade it to, and the
    alias gate is what says so."""
    root, first, second = merge_project
    before = {p: p.read_text() for p in (first, second)}
    assert doc_refs.upgrade_legacy_spellings() == []
    assert all(p.read_text() == t for p, t in before.items())


def test_upgrading_is_idempotent(merge_project):
    """`luria repair`'s contract: the job that pushes a repair runs again on
    what it pushed."""
    root, first, _ = merge_project
    concretize.run()
    (root / "CONTRIBUTING.md").write_text(
        f"# Late\n\nPer {first.stem}.\n")
    assert doc_refs.upgrade_legacy_spellings()
    assert doc_refs.upgrade_legacy_spellings() == []


def test_repair_is_where_the_upgrade_runs(merge_project, capsys):
    """The lint names `luria repair` as the remedy, so the remedy has to be in
    `luria repair` — the defect #312 reports is that the report named a
    command that did not do it."""
    root, first, _ = merge_project
    concretize.run()
    straggler = root / "CONTRIBUTING.md"
    # A link, not a bare code: `link --fix` runs first inside `repair` and
    # would clear a bare one on its own, which is precisely the shape #310
    # says is already covered. The other shapes are what needed a home.
    straggler.write_text(f"# Late\n\nPer [{first.stem}]({first.stem}.md).\n")

    assert straggler in repair.apply()
    assert "old spelling" in capsys.readouterr().out
    assert doc_refs.legacy_spellings() == []


def test_a_file_with_no_temporary_spelling_is_not_scanned(merge_project, monkeypatch):
    """Every temporary code is spelled `PREFIX-tmp…`, so a file without
    `-tmp` in it holds none: its code and fence spans are not computed,
    for every scheme in turn, to find nothing (a sixth of a repair)."""
    root, first, _ = merge_project
    concretize.run()
    (root / "CONTRIBUTING.md").write_text("# Plain\n\nNo codes here.\n")
    scanned = []
    real = doc_refs._code_span_spans
    monkeypatch.setattr(doc_refs, "_code_span_spans",
                        lambda text: scanned.append(text) or real(text))
    assert doc_refs.upgrade_legacy_spellings() == []
    assert not any("No codes here" in t for t in scanned)


# --- asked of a ref, before a branch is cut from it (#325) ------------------

def _commit(root: Path) -> None:
    for args in (["add", "-A"], ["commit", "-qm", "numbered"]):
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                        *args], cwd=root, check=True)


def test_check_reads_a_ref_not_the_working_tree(merge_project, capsys):
    root, first, second = merge_project
    subprocess.run(["git", "tag", "merged"], cwd=root, check=True)
    concretize.run()
    _commit(root)
    concretize.run(check=True, ref="HEAD")
    assert "no temporary codes in HEAD" in capsys.readouterr().out
    with pytest.raises(SystemExit) as stop:
        concretize.run(check=True, ref="merged")
    assert stop.value.code == 1
    said = capsys.readouterr().err
    assert "2 temporary code(s) awaiting concretization in merged" in said
    for path in (first, second):
        assert f"  {path.stem}  record/decisions.d/{path.name}" in said


def test_a_record_below_the_repository_s_top_reads_its_own_folder(
        tmp_path, monkeypatch, capsys):
    root = tmp_path / "sub"
    (root / "record/decisions.d").mkdir(parents=True)
    (root / "luria.yaml").write_text(merged(TOML))
    monkeypatch.setenv("LURIA_ROOT", str(root))
    config.reset()
    name = new.new_entry("adr", {"title": "Nested"}, None).stem
    subprocess.run(["git", "init", "-q", "."], cwd=tmp_path, check=True)
    _commit(tmp_path)
    with pytest.raises(SystemExit):
        concretize.run(check=True, ref="HEAD")
    assert f"{name}  record/decisions.d/{name}.md" in capsys.readouterr().err


def test_a_ref_that_cannot_be_read_is_not_a_clean_answer(
        merge_project, capsys):
    with pytest.raises(SystemExit) as stop:
        concretize.run(check=True, ref="origin/nowhere")
    assert stop.value.code == 2
    assert "cannot read origin/nowhere" in capsys.readouterr().err


def test_a_ref_without_check_is_refused(merge_project):
    _, first, _ = merge_project
    with pytest.raises(SystemExit, match="--ref goes with --check"):
        concretize.run(ref="HEAD")
    assert first.exists()
