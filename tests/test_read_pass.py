# tests/test_read_pass.py
"""A pass shares loaded schemes with every reader inside it, not only views.

One `luria lint` of nucleation loaded its schemes 178 times — every check,
report and status section loaded the ones it needed — and built 194,000
document objects to do it, nearly a minute of its warm run. The lint reads
and writes nothing, so it is one pass: each scheme is loaded once.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from luria import adr_index, bindings, lint, read_pass, writes  # noqa: E402
from luria.config import current  # noqa: E402


def _doc(root: Path, number: int, title: str = "") -> Path:
    path = root / "record" / "decisions.d" / f"ADR-{number:03d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    title = title or f"Decision {number}"
    path.write_text(
        f"---\nstatus: Active\ntitle: '{title}'\ntags:\n- t\n"
        f"date: '2026-01-01'\n---\n\n# ADR-{number:03d}: {title}\n\nBody.\n",
        encoding="utf-8")
    return path


def _count_builds(monkeypatch) -> list[str]:
    built = []
    real = adr_index._read_scheme
    monkeypatch.setattr(adr_index, "_read_scheme",
                        lambda s: built.append(s.prefix) or real(s))
    return built


def test_outside_a_pass_every_load_reads(project, monkeypatch):
    _doc(project, 1)
    built = _count_builds(monkeypatch)
    scheme = current().schemes["ADR"]
    adr_index.load_scheme(scheme)
    adr_index.load_scheme(scheme)
    assert built == ["ADR", "ADR"]


def test_inside_a_pass_a_scheme_loads_once(project, monkeypatch):
    _doc(project, 1)
    built = _count_builds(monkeypatch)
    scheme = current().schemes["ADR"]
    with read_pass.one_pass():
        first = adr_index.load_scheme(scheme)
        second = adr_index.load_scheme(scheme)
    assert built == ["ADR"]
    assert [d.code for d in first] == ["ADR-001"]
    assert first[0] is second[0], "the documents are shared"
    first.append(None)
    assert len(second) == 1, "the list is the caller's own"


def test_a_document_built_by_its_scheme_is_shared(project):
    path = _doc(project, 1)
    scheme = current().schemes["ADR"]
    with read_pass.one_pass():
        [loaded] = adr_index.load_scheme(scheme)
        assert adr_index.document(path, scheme) is loaded


def test_a_write_inside_the_pass_is_seen(project):
    """`luria link --fix` and `repair` write and read back in one process;
    a pass must not answer for a document they changed."""
    path = _doc(project, 1, "Before")
    scheme = current().schemes["ADR"]
    with read_pass.one_pass():
        assert adr_index.load_scheme(scheme)[0].title == "Before"
        writes.write_text(path, path.read_text().replace("Before", "After"))
        assert adr_index.load_scheme(scheme)[0].title == "After"
        assert adr_index.document(path, scheme).title == "After"


def test_the_pass_ends_with_the_block(project, monkeypatch):
    _doc(project, 1)
    with read_pass.one_pass():
        with read_pass.one_pass():
            pass
        assert read_pass.active(), "a nested block does not end the pass"
    assert not read_pass.active()


def test_one_lint_loads_each_scheme_once(project, monkeypatch):
    _doc(project, 1)
    _doc(project, 2)
    built = _count_builds(monkeypatch)
    try:
        lint.run()
    except SystemExit:
        pass                                # findings are not this test's point
    assert built, "the lint read the scheme"
    assert len(built) == len(set(built)), f"loaded more than once: {built}"


# --- the corpus listings, shared until any write ------------------------------

def test_inside_a_pass_the_file_listings_are_read_once(project, monkeypatch):
    """`bindings.files` and `scanned_files` list the corpus, and one lint asked for
    them 32 and 26 times: inside a pass each is listed once."""
    from luria import doc_refs, ref_status
    _doc(project, 1)
    globbed = []
    real = type(project).rglob
    monkeypatch.setattr(type(project), "rglob", lambda self, pat: globbed.append(pat) or real(self, pat))
    with read_pass.one_pass():
        first = bindings.files("bare-references")
        n = len(globbed)
        assert bindings.files("bare-references") == first and len(globbed) == n
        assert ref_status.scanned_files() == ref_status.scanned_files()
        first.append(None)
        assert None not in bindings.files("bare-references"), "the list is the caller's own"


def test_any_write_in_a_pass_lists_the_corpus_again(project):
    """Repair writes files that are not scheme documents (a README it links),
    and the corpus fingerprint holds their mtimes: so every write, not only a
    document's, ends what the listing shared."""
    from luria import doc_refs, ref_status
    _doc(project, 1)
    readme = project / "README.md"
    readme.write_text("# Readme\n", encoding="utf-8")
    with read_pass.one_pass():
        before = ref_status._fingerprint()
        writes.write_text(readme, "# Readme, longer now\n")
        assert ref_status._fingerprint() != before
        new = project / "CONTRIBUTING.md"
        new.parent.mkdir(exist_ok=True)
        writes.write_text(new, "# New\n")
        assert new in bindings.files("bare-references")


def test_inside_a_pass_the_facts_with_citations_are_one_list(project):
    """`derive` keys its in-process memo on the facts list's identity, and the
    facts with citations were a new list on every call: every program that
    reads citations was solved again, its whole fact text rebuilt and
    digested, though nothing had changed."""
    from luria import facts
    _doc(project, 1)
    facts.facts()          # the first ask makes the fact cache, a write
    with read_pass.one_pass():
        first = facts.facts()
        assert facts.facts() is first
        writes.write_text(project / "README.md", "# Readme\n")
        assert facts.facts() is not first, "a write ends the sharing"


def test_the_frontmatter_checks_parse_no_document_again(project, monkeypatch):
    """`check_frontmatter` parsed every document itself and `check_form_text`
    deep-copied every one's frontmatter, though both only read it: they read
    the parse every reader shares."""
    from luria import lint
    _doc(project, 1)
    adr_index.load_scheme(current().schemes["ADR"])      # parsed once
    parses = []
    real = adr_index.parse_frontmatter
    monkeypatch.setattr(adr_index, "parse_frontmatter",
                        lambda text: parses.append(1) or real(text))
    errors: list[str] = []
    lint.check_frontmatter(errors)
    lint.check_form_text(errors)
    assert parses == []
    assert not [e for e in errors if "ADR-001" in e]
