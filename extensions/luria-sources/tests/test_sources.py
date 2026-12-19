"""Does a document's identifier name the document's subject? (#166)

The failure this exists for is not a broken link — it is a *working* link to
the wrong paper. 53 of 139 arXiv identifiers in `anthology-of-the-sota`
resolved to real papers on unrelated subjects and stayed green for two years,
because every check in the lint asked whether a reference pointed somewhere
and none asked whether it pointed where it said.

Nothing here opens a socket: the resolved titles come from the committed
lockfile, exactly as the lint reads them.
"""
from _config import merged
import json

import pytest

from luria import config, lint
from luria_sources import ask as asking, check, titles
import urllib.error

SOURCE_BASE = (
    r"""
issue_url: https://example.test/issues/{n}
remotes:
  ARXIV:
    uid: (\d{4})[.:](\d{4,5})
    url: https://arxiv.org/abs/{1}.{2}
schemes:
  LIT:
    dir: record/literature.d
    render: index
    output: docs/literature
extensions:
  sources:
    network: never
    titles:
      ARXIV:
        url: https://export.example/api?id={1}.{2}
        pattern: <title>(.*?)</title>
"""
)


def _project(project, extra: str = "", network: str = "never") -> None:
    (project / "record" / "literature.d").mkdir(parents=True, exist_ok=True)
    (project / "docs" / "literature").mkdir(parents=True, exist_ok=True)
    (project / "luria.yaml").write_text(merged(
        SOURCE_BASE, {"extensions": {"sources": {"network": network}}}, extra))
    config.reset()


def _note(project, number: int, title: str, arxiv: str,
          directive: str = "") -> None:
    head = f"status: Active\ntitle: '{title}'\n"
    if directive:
        head += f"# {directive}\n"
    head += f"arxiv: '{arxiv}'\n"
    (project / "record" / "literature.d" / f"LIT-{number:03d}.md").write_text(
        f"---\n{head}---\n\n# LIT-{number:03d}: {title}\n\nBody.\n")


def _resolved(project, entries: dict[str, str]) -> None:
    (project / "remotes.lock.json").write_text(json.dumps(
        {"titles": {k: {"title": v} for k, v in entries.items()}}))


def test_an_identifier_naming_a_different_paper_is_reported(project):
    """The whole point. `2305.10755` is a real arXiv paper and a valid
    identifier; it is simply not the PaLM 2 technical report, and no check
    that stops at "does this resolve" can say so."""
    _project(project)
    _note(project, 99, "PaLM 2 Technical Report", "2305.10755")
    _resolved(project, {
        "ARXIV/2305.10755": "Measurement-Device-Independent Quantum Secret Sharing"})
    flagged, _, _ = check.mismatch_lines()
    assert len(flagged) == 1
    assert "Quantum Secret Sharing" in flagged[0]
    assert "PaLM 2 Technical Report" in flagged[0]


def test_an_agreeing_identifier_is_silent(project):
    _project(project)
    _note(project, 1, "Adam: A Method for Stochastic Optimization", "1412.6980")
    _resolved(project, {
        "ARXIV/1412.6980": "Adam: A Method for Stochastic Optimization"})
    assert check.mismatch_lines() == ([], [], [])


def test_wrapping_case_and_punctuation_do_not_count_as_disagreement(project):
    """A recorded title keeps its own capitalisation and line breaks. Only the
    words decide, or the check would fire on every document that was typed by
    a human rather than pasted."""
    _project(project)
    _note(project, 2, "GQA:  Training Generalized  Multi-Query Transformer models",
          "2305.13245")
    _resolved(project, {
        "ARXIV/2305.13245":
            "GQA: Training Generalized Multi-Query Transformer Models"})
    assert check.mismatch_lines() == ([], [], [])


def test_a_truncated_title_is_a_disagreement(project):
    """The tempting case to forgive, and it is not forgiven. Dropping a
    subtitle is usually harmless and sometimes not: one record read "Neural
    Networks are Surprisingly Modular" for a paper about *Pruned* networks,
    which is a weaker claim wearing a stronger title. The directive is how a
    deliberate trim is recorded, so the judgement lands on a person."""
    _project(project)
    _note(project, 19, "The Lottery Ticket Hypothesis", "1803.03635")
    _resolved(project, {
        "ARXIV/1803.03635":
            "The Lottery Ticket Hypothesis: Finding Sparse, Trainable Neural Networks"})
    flagged, _, _ = check.mismatch_lines()
    assert len(flagged) == 1


def test_an_escaped_title_is_not_a_mismatch(project):
    """Found by running the check on a real corpus: arXiv's Atom feed returns
    "Better &amp; Faster", and comparing that against what a person typed
    reported a mismatch on the escaping. A false positive is how a check gets
    switched off, so entities are unescaped at the fetch."""
    _project(project)
    _note(project, 7, "Better & Faster Large Language Models via Multi-token Prediction",
          "2404.19737")
    _resolved(project, {"ARXIV/2404.19737":
                        "Better & Faster Large Language Models via Multi-token Prediction"})
    assert check.mismatch_lines() == ([], [], [])


def test_html_entities_are_unescaped_at_the_fetch(project, monkeypatch):
    """The fix belongs at the fetch, not at the comparison: the lockfile
    should record what the title IS, so a reader of the diff sees a title
    rather than markup."""
    _project(project)
    body = "<entry><title>Better &amp; Faster Models</title></entry>"
    monkeypatch.setattr(asking.urllib.request, "urlopen",
                        lambda *a, **k: _FakeResponse(body))
    got = asking._once("https://example.test/x", "<entry>.*?<title>(.*?)</title>")
    assert got.title == "Better & Faster Models"


class _FakeResponse:
    def __init__(self, body): self._body = body.encode()
    def read(self): return self._body
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_a_source_ok_directive_acknowledges_it(project):
    """A nickname the project prefers is legitimate and common — 22 of the 53
    were this class. Without an acknowledgement the check is noisy enough to
    be switched off."""
    _project(project)
    _note(project, 12, "AdamW: Decoupled Weight Decay Regularization",
          "1711.05101",
          directive="source-ok: 1711.05101 — the optimizer's name, kept on purpose")
    _resolved(project, {"ARXIV/1711.05101": "Decoupled Weight Decay Regularization"})
    flagged, _, stale = check.mismatch_lines()
    assert flagged == [] and stale == []


def test_a_source_ok_that_excuses_nothing_is_reported(project):
    """Same bargain every other directive strikes: an acknowledgement cannot
    outlive what it excused, or the record fills with permissions nobody can
    audit."""
    _project(project)
    _note(project, 1, "Adam: A Method for Stochastic Optimization", "1412.6980",
          directive="source-ok: 1412.6980 — this one agrees, so it excuses nothing")
    _resolved(project, {
        "ARXIV/1412.6980": "Adam: A Method for Stochastic Optimization"})
    flagged, _, stale = check.mismatch_lines()
    assert flagged == []
    assert len(stale) == 1 and "matches no identifier" in stale[0]


def test_a_hermetic_build_answers_only_from_the_lockfile(project):
    """`network = "never"` is the train, and the deliberately hermetic CI. It
    reports what the lockfile knows and stays quiet about the rest."""
    _project(project)
    _note(project, 1, "Adam: A Method for Stochastic Optimization", "1412.6980")
    _resolved(project, {})
    assert check.mismatch_lines() == ([], [], [])


def test_an_unchecked_identifier_is_reported_when_asking_failed(project,
                                                                monkeypatch):
    """The hole the first version shipped with. A citation is never more
    likely to be wrong than in the minutes after it is typed, and back then
    the check passed exactly then — nothing had resolved it yet, and no entry
    read as agreement."""
    _project(project, network="auto")
    _note(project, 1, "Attention Is All You Need", "2401.02385")
    _resolved(project, {})
    monkeypatch.setattr(check, "ask",
                        lambda ident: asking.Fetched("throttled",
                                                      detail="HTTP 429"))
    flagged, unchecked, _ = check.mismatch_lines()
    assert flagged == []
    assert len(unchecked) == 1 and "429" in unchecked[0]


def test_the_lint_asks_about_what_the_lockfile_cannot_answer(project,
                                                             monkeypatch):
    """Under "auto" the lockfile is a cache, not the boundary of what may be
    known — so a freshly typed wrong citation is caught on the run that adds
    it, without anyone remembering a command."""
    _project(project, network="auto")
    _note(project, 8, "Attention Is All You Need", "2401.02385")
    _resolved(project, {})
    monkeypatch.setattr(check, "ask",
                        lambda ident: asking.Fetched(
                            "ok", title="TinyLlama: An Open-Source Small Language Model"))
    flagged, unchecked, _ = check.mismatch_lines()
    assert unchecked == []
    assert len(flagged) == 1 and "TinyLlama" in flagged[0]


def test_the_lint_does_not_write_the_lockfile(project, monkeypatch):
    """It used to, and keeping what it learned was the right instinct — but
    the lint runs on every branch, so persisting there made a file every
    contribution rewrites (DP-002). The answer is kept where merges
    serialize; the check only reads."""
    _project(project, network="auto")
    _note(project, 8, "Attention Is All You Need", "2401.02385")
    _resolved(project, {})
    before = (project / "remotes.lock.json").read_text()
    monkeypatch.setattr(check, "ask",
                        lambda ident: asking.Fetched("ok", title="TinyLlama"))
    check.mismatch_lines()
    assert (project / "remotes.lock.json").read_text() == before
    assert check.state() == {}


def test_the_lint_still_reports_what_it_learned_without_keeping_it(
        project, monkeypatch):
    """Not writing is not the same as not asking: the early-warning half of
    the check — a wrong citation caught on the run that adds it — is what the
    fetch is for, and it survives the write being removed."""
    _project(project, network="auto")
    _note(project, 9, "Attention Is All You Need", "2401.02385")
    _resolved(project, {})
    monkeypatch.setattr(check, "ask",
                        lambda ident: asking.Fetched("ok", title="TinyLlama"))
    flagged, unchecked, _ = check.mismatch_lines()
    assert len(flagged) == 1 and "TinyLlama" in flagged[0]
    assert unchecked == []
    assert check.state() == {}


def test_an_identifier_upstream_does_not_have_is_its_own_finding(project):
    """404 is an answer, and a different one from "I could not ask". Recorded
    in the lockfile as such so it is not re-fetched forever."""
    _project(project)
    _note(project, 9, "A Paper That Was Withdrawn", "2401.99999")
    _resolved(project, {})
    (project / "remotes.lock.json").write_text(json.dumps({"titles": {
        "ARXIV/2401.99999": {"status": "absent", "detail": "HTTP 404"}}}))
    flagged, _, _ = check.mismatch_lines()
    assert len(flagged) == 1 and "names nothing upstream" in flagged[0]


def test_a_404_is_an_answer_and_a_429_is_not(project):
    """The distinction the first version lacked: it retried everything and
    reported every failure alike, so a throttled batch wrote nothing and read
    afterwards as agreement."""
    assert asking.Fetched("absent").known
    assert asking.Fetched("ok", title="x").known
    assert not asking.Fetched("throttled").known
    assert not asking.Fetched("unreachable").known


def test_the_lint_carries_the_class(project):
    _project(project)
    _note(project, 99, "PaLM 2 Technical Report", "2305.10755")
    _resolved(project, {"ARXIV/2305.10755": "Something Else Entirely"})
    assert "source-mismatch" in {name for name, _, _ in lint.status_sections()}


def test_the_title_url_indexes_the_uid_capture_groups(project):
    """A recipe's `url` places the remote's uid groups by position, so a
    metadata API that wants the identifier restructured needs one line, not
    a second subsystem."""
    _project(project)
    remote = config.current().remotes["ARXIV"]
    assert asking._title_url(remote, "https://x.example/api?id={1}.{2}",
                             "2502.11089") == "https://x.example/api?id=2502.11089"


def test_a_remote_with_no_recipe_is_not_asked(project):
    """Most remotes are records, not metadata APIs. Declaring no recipe means
    the check has no opinion, rather than an opinion it cannot support."""
    _project(project, extra=r"""
                            remotes:
                              TICKET:
                                uid: '[A-Z]+-\d+'
                                url: https://tickets.example/{uid}
                            """)
    ident = check.Identifier(path=project / "n.md", code="LIT-001",
                             remote="TICKET", uid="OPS-1", recorded="", line=1)
    assert asking.ask(ident) is None


def test_a_recipe_for_an_undeclared_remote_is_refused(project):
    _project(project, extra={"extensions": {"sources": {"titles": {
        "NOPE": {"url": "https://x/{uid}", "pattern": "(.*)"}}}}})
    with pytest.raises(ValueError, match="no remote `NOPE`"):
        check.identifiers()


def test_an_unknown_network_policy_is_refused(project):
    _project(project, network="sometimes")
    with pytest.raises(ValueError, match="sometimes"):
        check.identifiers()


def test_require_fails_the_unchecked_class_and_says_why(project, monkeypatch):
    """`network: require` is a statement about what a green build means. It
    promotes `source-unchecked` without `fail_on` naming it, and the failure
    names the setting rather than a `fail_on` the project never wrote."""
    _project(project, network="require")
    _note(project, 1, "Attention Is All You Need", "2401.02385")
    _resolved(project, {})
    monkeypatch.setattr(check, "ask", lambda ident: asking.Fetched(
        "throttled", detail="HTTP 429"))
    errors: list[str] = []
    lint.report_warnings(errors)
    assert any('`extensions.sources.network: "require"`' in e for e in errors)
    assert any("2401.02385" in e for e in errors)


def _ident(project, uid):
    return check.Identifier(path=project / "note.md", code="LIT-001",
                              remote="ARXIV", uid=uid, recorded="", line=1)


def _raises(code, headers=None):
    def go(*a, **k):
        raise urllib.error.HTTPError("https://example.test/x", code, "refused",
                                     headers or {}, None)
    return go


def test_a_406_is_a_throttle_because_that_is_what_arxiv_means_by_it(
        project, monkeypatch):
    """Found on a real corpus: eight identifiers sat unverified for hours
    reported as "unreachable — HTTP 406" while arXiv was up and answering
    other requests. Hitting the same endpoint three times, two seconds apart,
    returned 406, then 429, then 429 for one identifier — the host uses the
    two interchangeably to shed load (#292).

    The RFC meaning of 406 is content negotiation, which does not apply here:
    luria only ever sends requests it built itself from a remote's own url
    template, so there is nothing for a server to negotiate away."""
    _project(project)
    monkeypatch.setattr(asking.urllib.request, "urlopen", _raises(406))
    assert asking._once("https://example.test/x", "(.*)").status == "throttled"


def test_a_throttling_remote_is_asked_once_and_then_believed(
        project, monkeypatch):
    """The cost of the old classification was not the missing retry — arXiv
    sends no Retry-After, so there was nothing to wait for. It was that
    `unreachable` never trips the breaker in `ask`, so a sustained refusal
    cost one socket per unverified identifier, every run. That is the case
    the breaker exists for."""
    _project(project)
    calls = []

    def counted(*a, **k):
        calls.append(1)
        raise urllib.error.HTTPError("https://example.test/x", 406,
                                     "refused", {}, None)

    monkeypatch.setattr(asking.urllib.request, "urlopen", counted)
    asking.forget_refusals()
    first = asking.ask(_ident(project, "2401.00001"))
    second = asking.ask(_ident(project, "2401.00002"))
    assert first.status == second.status == "throttled"
    assert len(calls) == 1, "the second identifier should reuse the refusal"
    assert "not asked again" in second.detail


def test_a_real_outage_is_still_unreachable(project, monkeypatch):
    """The reclassification is narrow. A 500 says the host is broken, not
    that it is rationing, and it keeps the status that says so."""
    _project(project)
    monkeypatch.setattr(asking.urllib.request, "urlopen", _raises(500))
    assert asking._once("https://example.test/x", "(.*)").status == "unreachable"


# --- Spelling is not disagreement (#340) -----------------------------------
#
# Found when arXiv began returning `LIT-655`'s title in TeX and a build went red
# on a paper the PR never touched. Each pair below is one title spelled two
# ways; none is a judgement call, so none should need a `source-ok:`.

@pytest.mark.parametrize("recorded, upstream", [
    # TeX math against a Unicode superscript.
    ("Self-attention Does Not Need O(n²) Memory",
     "Self-attention Does Not Need $O(n^2)$ Memory"),
    # A TeX control word for a symbol against the symbol (micro sign and mu).
    ("u-µP: The Unit-Scaled Maximal Update Parametrization",
     "u-$\\mu$P: The Unit-Scaled Maximal Update Parametrization"),
    ("u-μP: The Unit-Scaled Maximal Update Parametrization",
     "u-$\\mu$P: The Unit-Scaled Maximal Update Parametrization"),
    # Accents, as a TeX macro and as Unicode, against the bare letter.
    ("Schrodinger Bridges for Generative Modeling",
     "Schr\\\"odinger Bridges for Generative Modeling"),
    ("Schrodinger Bridges for Generative Modeling",
     "Schrödinger Bridges for Generative Modeling"),
    ("Schrödinger Bridges for Generative Modeling",
     "Schr\\\"{o}dinger Bridges for Generative Modeling"),
])
def test_one_title_spelled_two_ways_is_one_title(recorded, upstream):
    assert titles.normalize(recorded) == titles.normalize(upstream)


def test_a_tex_spelling_upstream_is_silent_end_to_end(project):
    """The motivating case, through the lint's own path."""
    _project(project)
    _note(project, 655, "Self-attention Does Not Need O(n²) Memory", "2112.05682")
    _resolved(project, {
        "ARXIV/2112.05682": "Self-attention Does Not Need $O(n^2)$ Memory"})
    assert check.mismatch_lines() == ([], [], [])


@pytest.mark.parametrize("a, b", [
    # A different Greek letter is a different word.
    ("$\\mu$P", "$\\nu$P"),
    # A different digit is a different claim.
    ("O(n^2) Memory", "O(n^3) Memory"),
    # A nickname is not a spelling.
    ("AdamW: Decoupled Weight Decay Regularization",
     "Decoupled Weight Decay Regularization"),
])
def test_folding_spelling_does_not_fold_meaning(a, b):
    assert titles.normalize(a) != titles.normalize(b)


def test_resolve_refuses_a_record_that_never_named_the_extension(
        project, capsys):
    from luria_sources import cli
    with pytest.raises(SystemExit) as stopped:
        cli.resolve()
    assert stopped.value.code == 1
    assert "extensions.sources" in capsys.readouterr().err


def test_the_identifier_check_sends_luria_user_agent(project, monkeypatch):
    """All of luria's traffic carries the configured agent, this package's
    included: it builds its requests with `luria.fetch.request`."""
    _project(project)
    seen = {}

    def fake(req, *a, **k):
        seen["agent"] = req.get_header("User-agent")
        raise urllib.error.HTTPError(req.full_url, 404, "gone", {}, None)

    monkeypatch.setattr(asking.urllib.request, "urlopen", fake)
    asking._once("https://example.test/x", "<title>(.*?)</title>")
    assert seen["agent"] == config.current().user_agent
