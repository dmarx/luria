"""The record description's facts are derived from the loaded config, not
transcribed. mantle lays them out (`record-description`, ADR-180); what
luria owns is that each is a row, and mantle's vectors test the page.

Every test here is the same property from a different side: **a family a
project declares is a row on its page, whether or not anyone remembered to
describe it.** A page that merely *looks* right against this repo's own
config would be worth nothing — a hand-written one looks right too, and that
is the failure this module exists to prevent (DP-3). So the fixtures declare
shapes Luria does not ship: an `RFC` scheme, two journals, a renamed fragment
directory. Anything hardcoded to `ADR`/`devlog` fails them.
"""
from _config import merged
import pytest

from luria import adr_index, config, record_doc
from luria.config import current


def facts() -> dict:
    """What mantle's `record-description` lays out (ADR-180): luria derives
    the facts, and the prose and layout are mantle's."""
    return record_doc.context(current())


def cells(rows: list[list[str]]) -> str:
    return "\n".join(" | ".join(r) for r in rows)


@pytest.fixture
def unusual(tmp_path, monkeypatch):
    """A project whose record shares no vocabulary with Luria's own."""
    (tmp_path / "spec.d").mkdir()
    (tmp_path / "notes.d").mkdir()
    (tmp_path / "incidents.d").mkdir()
    (tmp_path / "news.d").mkdir()
    (tmp_path / "luria.yaml").write_text("""
issue_url: https://example.test/issues/{n}
stale_days: 14
paths:
  docs: documentation
schemes:
  RFC:
    dir: spec.d
fragments:
  news.d:
    file: NEWS.md
journals:
  notes:
    dir: notes.d
    output: documentation/notes
    granularity: year
    title: Field notes
  incidents:
    dir: incidents.d
    output: documentation/incidents
    title: Incidents
remotes:
  LU:
    name: luria
    repo: dmarx/luria
    dir: record/decisions.d
""")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    yield tmp_path
    config.reset()


def test_names_every_scheme_the_project_declared(unusual):
    rows = facts()["schemes"]
    assert [r[:2] for r in rows] == [["`RFC-001`", "`spec.d/`"]]
    # The shipped default is *absent*, because a declared family replaces it
    # whole (ADR-047). Facts that named ADR here would be describing Luria,
    # not this project.
    assert "ADR-001" not in cells(rows)


def test_names_every_journal_including_the_second(unusual):
    text = cells(facts()["journals"])
    for name, title, grain in [("notes", "Field notes", "year"),
                               ("incidents", "Incidents", "month")]:
        assert f"`{name}`" in text and title in text
        assert grain in text


def test_names_the_fragment_directory_and_its_target(unusual):
    text = cells(facts()["fragments"])
    assert "`news.d/`" in text and "`NEWS.md`" in text
    assert "changelog.d" not in text


def test_names_each_remote_by_the_prefix_a_citation_carries(unusual):
    text = cells(facts()["remotes"])
    assert "`LU-" in text and "dmarx/luria" in text


def test_filing_table_offers_exactly_what_the_cli_dispatches_on(unusual):
    """The commands are the CLI's own mapping, so the table cannot advertise
    a kind `luria new` would reject — the drift this page exists to not have."""
    from luria.new import kinds
    text = cells(facts()["filing"])
    for kind in kinds():
        assert f"--kind {kind} " in text, f"{kind} missing from the table"
    assert "--kind adr " not in text


def test_a_new_family_appears_without_touching_the_renderer(unusual):
    """The load-bearing claim, fired directly rather than inferred."""
    assert "POLICY-001" not in cells(facts()["schemes"])
    (unusual / "policy.d").mkdir()
    (unusual / "luria.yaml").write_text(merged(
        (unusual / "luria.yaml").read_text(),
        """
          schemes:
            POLICY:
              dir: policy.d
          """))
    config.reset()
    assert "`POLICY-001`" in cells(facts()["schemes"])


def test_settings_table_shows_what_changed_and_not_what_did_not(unusual):
    text = cells(facts()["settings"])
    assert "`stale_days` | `14` | `90`" in text
    # `fail_on` is untouched, so it is not a decision this project made.
    assert "fail_on" not in text


def test_a_nested_table_is_one_row_not_one_row_per_entry(project):
    """A baseline is one choice with an entry per class in it. Flattened all
    the way it buries every other row, which is how a diff stops being
    readable."""
    (project / "luria.yaml").write_text(merged(
        (project / "luria.yaml").read_text(),
        {"lint": {"baseline": {"broken-targets": 3, "stale-directives": 2}}}))
    config.reset()
    text = cells(facts()["settings"])
    assert "`lint.baseline`" in text
    assert "`lint.baseline.broken-targets`" not in text


def test_family_tables_stay_out_of_the_settings_diff(unusual):
    """They are the sections above, and a declared family is replaced whole
    rather than merged — "differs from the default" is not a question that
    means anything about one."""
    text = cells(facts()["settings"])
    for family in record_doc.FAMILIES:
        assert f"`{family}" not in text


def test_the_facts_are_the_same_after_luria_has_run(unusual):
    """Idempotence, and it has bitten once: a first draft asked the
    filesystem whether each path was a directory, so a directory a run
    created flipped a trailing slash — the page rendered, was written, and
    then compared unequal to itself. `luria index && luria lint` on a fresh
    `luria init` is where it surfaced."""
    first = facts()
    adr_index.run()
    assert facts() == first


def test_the_page_lands_where_the_docs_surface_is(unusual):
    assert current().record_doc == unusual / "documentation" / "record.md"


def test_the_fixer_leaves_it_alone(unusual):
    """It is made of example codes — `RFC-001` names nothing. Rewriting them
    into links would report the page to itself on the next lint."""
    assert current().is_generated(current().record_doc)


# --- what an entry must carry (#141) --------------------------------------

def test_no_scheme_demanding_more_than_the_standard_fields_is_no_contract(unusual):
    """mantle says "Nothing beyond the standard fields" for an empty list."""
    assert facts()["contracts"] == []


def test_each_obligation_is_listed_with_where_it_was_declared(unusual):
    path = unusual / "luria.yaml"
    path.write_text(merged(path.read_text(), {
        "schemes": {"RFC": {"axis": "tags", "fields": {"tags": {
            "many": True, "groups": {"track": {
                "tags": ["fast", "slow"], "require": "exactly-one"}}}}}}}))
    config.reset()
    path.write_text(merged(path.read_text(),
                           {"schemes": {"RFC": {"requires": ["champion"]}}}))
    config.reset()
    [rfc] = facts()["contracts"]
    section = "\n".join(rfc["lines"])
    assert rfc["prefix"] == "RFC"
    assert "`champion`" in section and "schemes.RFC.requires" in section
    assert "`track`" in section and "exactly one of `fast`, `slow`" in section
