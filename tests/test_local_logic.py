"""A record's own clingo programs, whose derived atoms are findings
(ADR-185).

    logic:
      orphans:
        program: logic/orphans.lp
        facts: [documents]
        report:
          uncited/1: A paper nothing cites.

Grounded beside nothing of luria's, over the fact families it names; held
to luria's own rule (one answer set); refused at load if it embeds a script
or includes a file; each reported atom a warning class `<program>.<pred>`,
acknowledged by `pattern-ok:` in the document its first argument names.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from luria import config, facts, lint, pattern_report

CONFIG = """\
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
    Retired: {}
schemes:
  LIT:
    dir: record/literature.d
    title: Reading
    fields:
      status: {vocabulary: statuses}
    references:
      cites: {scheme: LIT, many: true, required: false}
logic:
  orphans:
    program: logic/orphans.lp
    facts: [documents]
    report:
      uncited/1: A paper nothing cites.
"""

PROGRAM = """\
% A paper no other paper cites.
uncited(C) :- doc(C, "LIT"), not cited(C).
cited(C) :- ref_value(_, "cites", C).
"""


def _doc(root: Path, n: int, front: str = "", body: str = "Body.") -> Path:
    path = root / "record/literature.d" / f"LIT-00{n}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\ntitle: P{n}\n{front}"
                    f"date: '2026-01-01'\n---\n\n# LIT-00{n}: P{n}\n\n{body}\n",
                    encoding="utf-8")
    return path


def project(tmp_path, monkeypatch, cfg: str = CONFIG,
            program: str = PROGRAM) -> Path:
    (tmp_path / "luria.yaml").write_text(cfg)
    (tmp_path / "logic").mkdir(exist_ok=True)
    (tmp_path / "logic/orphans.lp").write_text(program)
    _doc(tmp_path, 1, "cites: [LIT-002]\n")
    _doc(tmp_path, 2)
    _doc(tmp_path, 3)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def sections() -> dict[str, list[str]]:
    return {n: rows for n, _, rows in lint.status_sections()}


def test_a_reported_atom_is_a_warning_class(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert "orphans.uncited" in lint.failable()
    assert "orphans.uncited" in lint.mutable()
    rows = sections()["orphans.uncited"]
    # LIT-002 is cited by LIT-001; the other two are cited by nothing.
    assert rows == ["record/literature.d/LIT-001.md: LIT-001",
                    "record/literature.d/LIT-003.md: LIT-003"]


def test_the_headline_says_what_the_program_says(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    heads = {n: h for n, h, _ in lint.status_sections()}
    assert "A paper nothing cites." in heads["orphans.uncited"]
    assert "pattern-ok: orphans.uncited" in heads["orphans.uncited"]


def test_pattern_ok_in_the_first_arguments_document(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    _doc(root, 3, body="Body.\n\n<!-- pattern-ok: orphans.uncited — the "
                       "survey everything else cites around -->")
    _doc(root, 2, body="Body.\n\n<!-- pattern-ok: orphans.uncited — stale -->")
    config.reset()
    found = pattern_report.findings()
    assert found.rows["orphans.uncited"] == [
        "record/literature.d/LIT-001.md: LIT-001"]
    assert found.acknowledged == 1
    assert [s for s in found.stale if "LIT-002" in s and "answers for no"
            in s]


def test_a_row_whose_first_argument_is_no_document(tmp_path, monkeypatch):
    """Reported at the config, where `mute` and `baseline` answer for it,
    never dropped: a row with nowhere to stand is still a finding."""
    project(tmp_path, monkeypatch, CONFIG.replace("uncited/1", "count/1"),
            PROGRAM + "count(N) :- N = #count { C : uncited(C) }.\n")
    assert sections()["orphans.count"] == ["luria.yaml: logic.orphans: 2"]


def test_a_program_reads_only_the_families_it_names(tmp_path, monkeypatch):
    """Naming a family is what builds it; a predicate of a family not named
    would read nothing, which reads as a clean record, so it is refused."""
    project(tmp_path, monkeypatch, program=PROGRAM
            + "titled(C) :- value(C, \"title\", _, _).\n")
    with pytest.raises(ValueError, match=r"value/4.*`values`"):
        config.current()


def test_more_than_one_answer_set_is_a_violation_naming_the_program(
        tmp_path, monkeypatch, capsys):
    project(tmp_path, monkeypatch, program=PROGRAM
            + "{ uncited(C) } :- doc(C, \"LIT\").\n")
    with pytest.raises(SystemExit):
        lint.run()
    err = capsys.readouterr().err
    assert "logic/orphans.lp" in err and "one answer set" in err


@pytest.mark.parametrize("program, says", [
    ('#script (python)\ndef f(): pass\n#end.\n' + PROGRAM, "#script"),
    ('#include "other.lp".\n' + PROGRAM, "#include"),
    ("uncited(C) :- doc(C, \"LIT\")\n", "pars"),
    ("other(C) :- doc(C, \"LIT\").\n", "uncited"),
])
def test_a_program_that_cannot_be_trusted_is_refused(tmp_path, monkeypatch,
                                                     program, says):
    project(tmp_path, monkeypatch, program=program)
    with pytest.raises(ValueError, match=says):
        config.current()


@pytest.mark.parametrize("old, new, says", [
    ("program: logic/orphans.lp", "program: logic/missing.lp", "missing.lp"),
    ("program: logic/orphans.lp", "program: ../outside.lp", "outside"),
    ("facts: [documents]", "facts: [documents, gossip]", "gossip"),
    ("uncited/1:", "uncited:", "predicate/arity"),
    ("orphans:", "broken-chains:", "built-in"),
])
def test_a_declaration_that_could_not_hold_is_refused(tmp_path, monkeypatch,
                                                      old, new, says):
    project(tmp_path, monkeypatch, CONFIG.replace(old, new))
    with pytest.raises(ValueError, match=says):
        config.current()


def test_the_interface_names_every_fact_luria_extracts(tmp_path, monkeypatch):
    """The families are an interface a record's program reads (ADR-185), so
    their predicates are declared in one table, and this holds the table to
    what `facts()` produces: a predicate added without it fails here."""
    project(tmp_path, monkeypatch)
    for family in facts.FAMILIES:
        if family in ("head", "citations"):
            continue                # need a repository / a scan to produce
        for fact in facts.facts(families={family}):
            assert facts.INTERFACE[family].get(fact.predicate) \
                == len(fact.args), (family, fact.predicate)
    assert set(facts.INTERFACE) == set(facts.FAMILIES)
