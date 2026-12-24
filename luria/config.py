"""Where a project keeps its record, and what its references look like.

Everything else in Luria is generic; this module is the one place that knows a
particular project. It reads `luria.yaml` from the project root:

    issue_url: https://github.com/owner/repo/issues/{n}

    paths:
      docs: docs
      decisions: record/decisions.d
      design_principles: docs/design-principles.md

    fragments:
      record/changelog.d: CHANGELOG.md   # collected into…

    journals:
      devlog:
        dir: record/devlog.d        # …whereas a journal's entries persist
        output: docs/devlog

    code:
      globs: ["src/**/*.py", "*.md"]

    vocabularies:                   # declared once, named by every scheme
      statuses:                     # that uses it (ADR-098)
        Active: {blurb: in force}

    schemes:
      ADR:
        dir: record/decisions.d     # ground truth, filed by hand
        output: docs/decisions      # the browsable view, generated
        fields:
          status: {vocabulary: statuses}

The layout this describes is the read/write boundary (ADR-021): everything a
contributor *files* lives under `record/`, every view a reader *browses* lives
under `docs/`. A scheme whose `output` is unset keeps the old collocated shape
— view beside sources — so a project that arrived before the split never has
to move anything.

Every key has a default, so a project with the conventional layout needs a
`luria.yaml` containing only `issue_url` — and Luria still runs without one, on
defaults alone, which is what makes `luria init` able to bootstrap.

Two merge rules, split by what a table *is* (ADR-047). A settings table —
`paths`, `code`, `lint`, `site` — merges per key: setting `docs` does not
clear `reports`. A **family** table — `schemes`, `fragments`, `journals`,
`remotes` — is replaced whole the moment the project declares it: the entries
are named by the project, so a family you write is yours entirely, and the
shipped `ADR` scheme is simply absent from a project that declares schemes
without it. Before this split, families merged too, which produced the two
limits that could only be documented, never obeyed: the default scheme could
not be removed, and a key it set (`output = "docs/decisions"`) could not be
unset by omission — only overridden.

The alternative was arguments threaded through every entry point. That works
until the second caller forgets one and the linter and the fixer disagree about
which files they cover — the exact class of bug ADR-002 exists to prevent. One
config object, resolved once from disk.
"""

from __future__ import annotations

from . import __version__

import hashlib
import os
import re
from contextlib import contextmanager
from dataclasses import dataclass, field as dcfield, fields as dcfields
import yaml
from functools import cached_property, lru_cache
from typing import ClassVar, cast

from omegaconf import OmegaConf
from pathlib import Path

CONFIG_NAME = "luria.yaml"

# The record already speaks YAML — every document's frontmatter is YAML, and
# so was every vocabulary file before they moved into the config. The config
# spoke TOML, and the lockfile JSON, for no reason either of them could state
# (ADR-098). One format is one set of quoting rules to know, and one
# parser to reason about when a regex in a `uid` does not mean what it looks
# like.

def _own_version() -> str:
    """luria's own version, for the user agent.

    `__version__`, minus the local segment — a git hash and a date, in a
    development checkout, which is noise in a header. A `.devN` suffix is
    kept, because a development build saying so is the honest thing for this
    field to do.
    """
    return __version__.split("+")[0]


DEFAULTS: dict = {
    "issue_url": "",
    "paths": {
        "docs": "docs",
        "decisions": "record/decisions.d",
        "design_principles": "docs/design-principles.md",
        # Committed with the other views rather than left in a build dir, so a
        # README badge has somewhere real to point (#35).
        "reports": "docs/reports",
    },
    "fragments": {
        "record/changelog.d": "CHANGELOG.md",
    },
    "code": {
        "globs": [],
        # Dated records: true about the day they were written, forever. Scanning
        # them for stale references produces permanent, unactionable noise. A
        # journal is one too, and is covered without being listed here — see
        # `Config.is_historical`.
        "historical": ["CHANGELOG.md"],
    },
    "schemes": {
        # Every relation the default scheme has is written here, where a
        # reader of the configuration reference can see it — none is
        # supplied by the code (the ADR on explicit relations).
        "ADR": {"dir": "record/decisions.d",
                "title": "Decisions",
                "blurb": ("A decision about how the project works, with the "
                          "alternatives it rejected. It is superseded when "
                          "the choice changes, and corrected in place, with "
                          "its version bumped, when only a reason was "
                          "wrong."),
                "successor": "superseded_by",
                "influence": "influenced_by",
                "references": {
                    "superseded_by": {
                        "scheme": "ADR", "many": True, "required": False,
                        "required_when": {"status": ["Superseded"]},
                        "forbidden_when": {"status": ["Active"]}},
                    "influenced_by": {
                        "scheme": "ADR", "many": True, "required": False},
                }},
    },
    # Sequences rendered from a relation the schemes already declare
    # (ADR-011 in the consumer record, #171). Empty for a project that
    # declares no relation worth walking, which is every project today.
    "chains": {},
    # Named path patterns a chain may walk in place of a field (#371). Empty
    # for a project whose lines all follow one reference field.
    "patterns": {},
    # Files that play a part by where they live — a pattern label (ADR-167).
    # Empty for a record whose patterns stand on documents alone.
    "roles": {},
    # Jinja templates rendered over the record into any file (ADR-130).
    # Empty for a project whose every view is one luria already generates.
    "views": {},
    # Other projects whose records this one cites, keyed by a short prefix. A
    # reference then composes: `LU-ADR-013` is that remote's decision 13
    # (ADR-016).
    "remotes": {},
    # Dated entries that persist and render into books (ADR-020). Unlike a
    # scheme, a journal entry has no number — its identity is when it was
    # written — and unlike a fragment directory, its sources are never consumed.
    "journals": {
        "devlog": {
            "dir": "record/devlog.d",
            "output": "docs/devlog",
            "granularity": "month",
            "title": "Development log",
        },
    },
    "stale_days": 90,
    # The status group, on each scheme's status field, that marks a document
    # undecided for the pending report. Empty keeps the built-in words until
    # the upgrade step declares them.
    "pending": "",
    # The reference fields that carry dependence: a document holding one of
    # these names a document it rests on. Empty is today's behaviour — the
    # pending report ranks by age and citation count, and nothing counts
    # what rests on an undecided document. Named, it adds that count.
    "reliance": [],
    # The dependents at which an undecided document is reported as
    # `load-bearing`. Unset, the class never fires.
    "load_bearing": None,
    # What luria announces when it opens a socket. The stdlib default is
    # `Python-urllib/3.x`, which names the language and nothing else — not
    # the tool, not the project, not a way to be reached — and is the shape
    # of traffic a metadata host rations first.
    #
    # `luria/<version>`, and deliberately nothing more. It names the software
    # honestly, the way `curl/8.0` and `Wget/1.21` do, and it carries no
    # contact: a URL or a mailbox in a shipped default would route every
    # user's traffic to whoever happens to maintain luria, which is a
    # person who did not agree to that and is not the operator a host wants
    # to reach anyway. The contact is the project's to add, which is why
    # this is configuration (ADR-115).
    "user_agent": f"luria/{_own_version()}",
    # The enforcement dial (ADR-035): warning classes named here fail the
    # lint instead of printing. Empty is the default posture — reported,
    # not enforced — and the acknowledgement directives keep working under
    # promotion, because only unacknowledged rows ever reach a class.
    "lint": {
        "fail_on": [],
        "mute": [],
        # The standing-findings dial (#307). `fail_on` makes a class fatal at
        # the first row, which a class with a legitimate residue can never
        # satisfy; `mute` hides the class including its new rows. Neither says
        # "this many is where we are, and more than this is a regression",
        # which is the only statement a warn-first lint can make about a
        # corpus that is not at zero and is not getting worse.
        #
        # Empty means every class is reported and none is held to a number —
        # the posture a project that has not thought about it should get. A
        # class named here with a count of 0 is `fail_on` by another name, and
        # that is fine: it is the same statement said in the dialect of this
        # dial.
        "baseline": {},
        # This project's own concrete nouns, for the `narrow-titles` class.
        # Luria ships NONE: the whole point of the check is that the words are
        # yours, and a shipped list would be some other project's vocabulary
        # wearing the authority of a default. Empty means the class never
        # fires, which is the right behaviour for a project that has not
        # thought about it (ADR-035's warn-first posture, one step further).
        "narrow_terms": [],
        # One reference field declared on several schemes that names a
        # different converse, direction, explanation or invariant on some of
        # them (`divergent-relations`, #423). Off: a project may mean the
        # difference, and per-scheme declarations are how luria has always
        # been written. `true` turns it on; a mapping of field name to
        # reason turns it on and acknowledges those fields' differences.
        "divergent_relations": False,
    },
    # The standing values of `luria repair`'s flags (ADR-138). A flag
    # only on the command line is one the CI repair never passes, so a record
    # that wants it everywhere would have to edit a workflow. Every flag of
    # `repair.run` has a key here, and the command line overrides it for one
    # run. All off: a repair a person did not ask for is not mechanical.
    # Components this record opts into, by entry-point name, each with its
    # own settings (`luria/extensions.py`). Empty: core ships none turned on.
    "extensions": {},
    "repair": {
        # Also remove acknowledgement codes that answer for no site
        # (`luria.prune`, #385).
        "prune_stale": False,
    },
    # Whole records nested inside this one (ADR-077, ADR-078). Empty for the
    # ordinary project, which contains no others.
    "include_records": [],
    # The relation registry and shared field definitions (#423). Empty is
    # the per-scheme config every record has had: each scheme declares its
    # own references and fields. Expanded into the schemes at load
    # (`registry.py`).
    "relations": {},
    "fields": {},
    # The published site (ADR-042). Every key is derivable from `issue_url`
    # for a GitHub project, so the conventional case needs no `site`
    # table at all — a default nobody has to read the docs to get.
    "site": {
        # Whether this record is published on the web at all. True because
        # every key below derives for a GitHub project and publishing is the
        # conventional case; `publish = false` is for a record that lives
        # only in its repository, and is how such a project turns off the
        # finding that its README names no site (DP-10).
        "publish": True,
        "title": "",
        "base_url": "",
        "source_url": "",
        "exclude": [],
        # Branding. All optional: unset means the generator's own look.
        "icon": "",
        "logo": "",
        "logo_dark": "",
        "theme": {},
        # How a page is titled: a template over {code} and {title} (#405).
        "page_title": "{code}: {title}",
        # One generated social-card image per page. On by default; the
        # first timed build found it was most of the build (DP-10's
        # disclosure side: a cost a project can see and opt out of).
        "social_cards": True,
    },
}

# `https://github.com/owner/repo/issues/{n}` → ("owner", "repo"). The one
# fact the site defaults are derived from, so a GitHub project that already
# configured issue links gets a title, a Pages URL and a source base free.
GITHUB_ISSUE_RE = re.compile(
    r"https?://github\.com/([^/]+)/([^/]+)/issues\b")


def find_root(start: Path | None = None) -> Path:
    """The project root: nearest ancestor with a `luria.yaml`, else with a
    `.git`, else the starting directory. Env var `LURIA_ROOT` wins, which is
    what lets the tests run against fixture trees."""
    if env := os.environ.get("LURIA_ROOT"):
        return Path(env).resolve()
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if (candidate / CONFIG_NAME).exists():
            return candidate
    for candidate in (here, *here.parents):
        if (candidate / ".git").exists():
            return candidate
    return here


def _merge(base: dict, override: dict) -> dict:
    """`base` with `override` folded into it, nested tables merging.

    `OmegaConf.merge` is the function, and the reason to route through it
    rather than hand-roll the recursion is that the schema below then applies
    to the result: a key the schema types as a string and the config gives a
    list is a load-time error naming the key, instead of a `TypeError` three
    modules away in whatever first reads it (ADR-098)."""
    merged = OmegaConf.merge(OmegaConf.create(base), OmegaConf.create(override))
    return cast(dict, OmegaConf.to_container(merged, resolve=True))


# unresolved-ok-block: ADR-tmp47fje — ADR-049's example of the shape, not a document
# A temporary code's tail: a literal `tmp` sentinel plus five base-36
# characters — `ADR-tmp47fje`. The alphabetic start keeps the numeric and
# temporary patterns disjoint by construction, and the spelled-out sentinel
# does two more jobs (ADR-049): a reader who has never met the convention still
# sees "provisional" at every citation site, and the prose pattern stops
# false-matching six-letter English after a prefix — `[a-z][a-z0-9]{5}`, the
# first shape, read "the ADR-review process" as a temporary reference.
TEMP_TAIL = r"tmp[a-z0-9]{5}"

# A scheme prefix as every generic reader of a code spells it: two letters or
# more. `schemes:` sets no upper bound, so neither does this — a cap of ten
# made `DISTINCTION-005` a citation the per-scheme pattern found and a code
# no directive, alias or remote reader could name.
PREFIX = r"[A-Za-z]{2,}"

# The fixture namespace (ADR-093). `FX` is the remote prefix whose every
# composed code resolves to the note saying it is an example (ADR-034); the
# names under it — `FXL` by convention, `FXM` where a second is needed — are
# for a fixture project's OWN schemes, so that a code a test suite writes is
# claimed by no scheme of the project running the suite. A leading match, not
# a substring one: reserving `FX` at the front of a prefix costs a project
# nothing it would have chosen, and reserving it anywhere would cost `AFX`.
FIXTURE_NAMESPACE = "FX"


def in_fixture_namespace(prefix: str) -> bool:
    """Whether a scheme prefix falls in the reserved fixture namespace."""
    return prefix.upper().startswith(FIXTURE_NAMESPACE)
_TEMP_TAIL_RE = re.compile(rf"^{TEMP_TAIL}$")


def is_temp_tail(tail: str) -> bool:
    """Whether a code's tail is a temporary one — the ONE place that decides.

    Every other spelling of this question composes `TEMP_TAIL` with a prefix to
    match a code or a filename. A caller holding only the tail asks here rather
    than inventing a cheaper test: `not tail.isdigit()` looks equivalent and
    is not, because it answers "this is not a number" — which a malformed tail
    also satisfies."""
    return bool(_TEMP_TAIL_RE.match(tail))


@dataclass(frozen=True)
class TagGroup:
    """A set of a scheme's tags that combine under a rule.

    `tags.yaml` declares what a tag *means*; this declares which of them may
    appear together, because some vocabularies are axes rather than piles. An
    argument is sound or overreaching or invalid — exactly one — and saying so
    in prose leaves it to be checked by nobody, which is how a rule becomes a
    comment.

    Opt-in per scheme: a scheme declaring no group is unconstrained, which is
    every scheme that exists today."""

    name: str
    tags: frozenset[str]
    # The frontmatter field whose values these are. A group constrains a
    # subset of ONE field's vocabulary, so it is declared under that field
    # and carries its name (ADR-098); it was `schemes.X.tag_groups`,
    # which could only ever mean `tags`.
    field: str = "tags"
    # "any" (the default — the group is a label, not an axis), "at-most-one",
    # or "exactly-one".
    require: str = "any"
    # Tags that forbid this whole group. `sound` excluding the failure modes
    # is the motivating case: naming how an argument fails contradicts saying
    # it does not.
    excluded_by: frozenset[str] = frozenset()
    # Prose this group's violations print after the citation (ADR-108, #273), for the
    # same reason a vocabulary carries one: the rule is mechanical and the
    # reason for it is not. A group has exactly one `require`, so one alert
    # needs no per-rule key.
    alert: str = ""
    # What this group is, at rest (#279) — the same pair a vocabulary and a
    # relation carry. A group's name is a slug; `label` is the phrase a view
    # uses and `blurb` says what the members have in common.
    label: str = ""
    blurb: str = ""
    # True when membership came from the vocabulary's `primary_for` keys
    # rather than an inline list. Carried so a reader of the generated record
    # page can tell which file to edit.
    derived: bool = False


REQUIRE_RULES = ("any", "at-most-one", "exactly-one")


@dataclass(frozen=True)
class RequiredWhen:
    """A field demanded only while another field says one of these things:

        schemes:
          SOTA:
            fields:
              promote_when:
                required_when:
                  status:
                  - Proposed
                  - Deferred

    `requires` says a field must always be there, which is right for identity
    — a title, a source. It is wrong for a field that is *about* a state: a
    practice at a provisional status should say what would settle it, and one
    already in force has nothing to be waiting for. Demanding the field of
    everything makes most documents carry a key with nothing to put in it,
    and demanding it of nothing is what a project has today (#170).

    The same condition is what `forbidden_when` takes, in the opposite sense:
    a field that may not be written while the condition holds — `superseded_by`
    on a document still in force (ADR-125, #191). One condition type
    for both keys, so there is one grammar to read and one to validate.

    One field against a set of literal values, and no more than that. Not
    negation, not conjunction, not an expression: a config that can state
    arbitrary predicates is a config nobody reads at a glance, and the whole
    value of this one is that a reader sees the rule in the line.

    Pure data. Deciding whether it holds of a document needs the field's
    *effective* value — a status carrying a note is still that status, a
    vocabulary field with a default is never absent — and only the compiled
    contract knows how to resolve that. `Contract.demands` does it, which
    also keeps this module from reaching up into ones that depend on it.
    """
    on: str
    values: tuple[str, ...]


@dataclass(frozen=True)
class PlainField:
    """A field declared in the `fields` table that carries no vocabulary —
    its type is "any truthy value", the same as a `requires` entry, and what
    it adds is when the requirement applies."""
    field: str
    required: bool = False
    many: bool = False
    required_when: RequiredWhen | None = None
    # When the field may not be written at all (ADR-125, #191).
    forbidden_when: RequiredWhen | None = None
    # No two documents in the scheme hold one value here (ADR-111, #165).
    # A type like the others: `many` says the field holds a list, `unique`
    # says its values are identifiers rather than descriptions. Opt-in for
    # the reason `invariant` is — a record that has not said its identifiers
    # are unique has not said they are, and a check over every field would
    # report a finding on `status` for every document in the corpus.
    unique: bool = False
    # What the field is for (#279). A plain field has no vocabulary to carry
    # the explanation, so without this there is nowhere at all to say what
    # `stage:` or `consensus:` means — the case with the least description
    # available had none.
    label: str = ""
    blurb: str = ""
    # What the value is, when it is one thing a check can test: `integer`,
    # a whole number, is the one type so far. A vocabulary names its values;
    # this is for a field a project orders by — a lead's rank — where the
    # values are a range rather than a list.
    type: str = ""
    # The value an absent field is read as, as a vocabulary's default is
    # (ADR-076): the source is never touched. Typed fields only.
    default: int | None = None
    # Inclusive bounds on an `integer` field; either may be left open.
    min: int | None = None
    max: int | None = None


# The types a plain field can declare.
FIELD_TYPES = ("integer",)


def whole(value) -> bool:
    """A whole number as YAML reads one: `True` is an int to Python and
    `yes` is True to YAML, so a boolean is not one."""
    return isinstance(value, int) and not isinstance(value, bool)


def _typed(where: str, spec: dict, required: bool, many: bool
           ) -> tuple[str, int | None, int | None, int | None]:
    """A plain field's `type`, `default`, `min` and `max`, checked against
    each other. Every refusal names the line to change."""
    kind = str(spec.get("type") or "")
    bounds = {k: spec.get(k) for k in ("default", "min", "max")
              if spec.get(k) is not None}
    if not kind:
        if bounds:
            raise ValueError(
                f"{where}: declares no type for "
                f"{', '.join(f'`{k}`' for k in bounds)} to be read against "
                f"— `type: integer` for a whole number, or `vocabulary` for "
                f"a named value")
        return "", None, None, None
    if kind not in FIELD_TYPES:
        raise ValueError(f"{where}: `type: {kind}` is not a type a field can "
                         f"declare (types: {', '.join(FIELD_TYPES)})")
    for key, value in bounds.items():
        if not whole(value):
            raise ValueError(f"{where}: `{key}: {value}` is not a whole "
                             f"number")
    if many:
        raise ValueError(f"{where}: `many` with `type: {kind}` — a typed "
                         f"field holds one value to order by; declare one "
                         f"field per value")
    if required and "default" in bounds:
        raise ValueError(f"{where}: `required` and `default` are exclusive — "
                         f"a field with a default is never absent")
    low, high = bounds.get("min"), bounds.get("max")
    default = bounds.get("default")
    if low is not None and high is not None and low > high:
        raise ValueError(f"{where}: `min: {low}` is above `max: {high}`")
    if default is not None and ((low is not None and default < low)
                                or (high is not None and default > high)):
        raise ValueError(f"{where}: `default: {default}` is outside the "
                         f"field's own range, {low} to {high}")
    return kind, default, low, high


@dataclass(frozen=True)
class FieldGroup:
    """Several fields of which an entry must carry some — a requirement that
    is satisfied by any of them, named for what they have in common:

        schemes:
          LIT:
            field_groups:
              source:
                fields:
                - arxiv
                - doi
                - url
                require: at-least-one   # or exactly-one, at-most-one

    `requires` demands every field it names; a paper that was never posted
    to arXiv but has a DOI, or only a URL, has a source all the same, and
    demanding `arxiv` of it is demanding the wrong thing. The group says
    what is actually required — *a source* — and which fields count as
    one. Opt-in per scheme, like a tag group (ADR-054)."""
    name: str
    fields: tuple[str, ...]
    require: str = "at-least-one"
    # Every field in the group is unique, said once (ADR-111, #165). It is
    # sugar and deliberately nothing more: each field is checked on its own,
    # so an `arxiv` and a `doi` that happen to be the same string do not
    # collide. Recognising one paper under two KINDS of identifier is
    # normalisation, which #165 separates out and does not ask for.
    unique: bool = False
    # What the group is, at rest (#279). `source` on LIT means *a citable
    # identifier*, which is the thing `arxiv`/`doi`/`url` have in common and
    # which none of the three names on its own.
    label: str = ""
    blurb: str = ""


FIELD_RULES = ("at-least-one", "exactly-one", "at-most-one")


@dataclass(frozen=True)
class RegisteredRelation:
    """One relation, declared once with both ends (#423).

        relations:
          supersession:
            field: superseded_by
            converse: supersedes
            derived: converse
            many: true
            required: false
            label: Superseded by
            converse_label: Supersedes
            between:
              CLAIM: [CLAIM, ARG]
              TERM: TERM

    Luria writes `superseded_by` on CLAIM and TERM, and `supersedes` on
    CLAIM, ARG and TERM, each naming the schemes that point at it. Per
    scheme, a relation used by many schemes was a copy on each, both ends,
    and nothing kept the copies in step: a converse named on five schemes
    and forgotten on eleven was valid on every one. Here there is one copy
    to forget nothing from.

    `between` maps each source scheme to the scheme or schemes it points
    at. A target in a remote's namespace is named and takes no converse,
    since the other record is not this one's to write into. `derived` says
    which side is computed: `converse`, `field`, or neither, for a pair
    that stores both. A scheme may still declare a registered field to
    narrow it there (`required`, `required_when`, `forbidden_when`,
    `label`, `blurb`); declaring it as anything else is refused, because
    then it would not be one relation. Expanded at load (`registry.py`),
    so everything downstream reads the per-scheme tables it always did."""
    field: str
    between: dict[str, tuple[str, ...]]
    converse: str = ""
    derived: str = ""
    many: bool = False
    required: bool = True
    label: str = ""
    blurb: str = ""
    explain: str = ""
    invariant: str = ""
    converse_label: str = ""
    converse_blurb: str = ""
    # Both sides written and kept in step by `link --fix` (ADR-174); see
    # `Reference.complete`.
    complete: bool = False
    # Whether views group documents by the forward field, a page per target,
    # as a reference's own `group` does. What a vocabulary field shared under
    # `fields:` becomes when the vocabulary is promoted to a scheme.
    group: bool = False


@dataclass(frozen=True)
class FieldUse:
    """How a scheme takes a field declared once under `fields:` (#423).

        fields:
          tags: {vocabulary: topics, closed: true, many: true, required: true}
        schemes:
          CLAIM:
            use: [tags]
          TERM:
            use: [tags]
            fields:
              tags: {required: false}

    A shared definition is a field table like any scheme's own. A scheme's
    own `fields.<name>`, where it has one, is laid over the shared
    definition key by key, so TERM above takes `tags` optional. Naming a
    field `fields:` does not define is refused."""
    use: tuple[str, ...] = ()


@dataclass(frozen=True)
class Reference:
    """A frontmatter field that holds a code from a named scheme.

        schemes:
          SOTA:
            references:
              source:
                scheme: LIT
                required: true
    `requires = ["source"]` already says the field must be there. What it
    cannot say is what the field MEANS, and the gap is wider than it looks: a
    required field is satisfied by any truthy value, so a practice citing a
    decision as its evidence passes, and so does one citing the string "a
    paper I read once". The rule the project was relying on — every practice
    names the paper behind it — was enforced only in the sense that the field
    was not blank.

    Declaring the relationship instead makes four checks out of one: present,
    shaped like a code, belonging to that scheme, resolving to a document
    (ADR-060).

    `converse` names the field holding the same relation read backwards —
    `extends` and `extended_by`, or `compared_against` naming itself, which
    is what symmetry *is*. Declaring it is what licenses `luria link --fix`
    to write one side from the other, and what makes a one-sided pair a
    finding; a relation with no declared converse is left entirely alone,
    because its reverse edge would be a guess (#178).

    `derived` marks one side of a directed pair as computed rather than
    stored. Only the other side — the primary — is ever written down; every
    reader gets the derived side from the converse (`relations.edges()`),
    and `luria repair` moves an entry written on the derived side to the
    primary side of the other document, or drops it where the primary
    already holds it. Exactly one side of a directed pair may say so, and a
    self-converse relation never does, since it is both of its own sides.

    A pair that marks neither side, and a symmetric relation, is stated once
    (ADR-174): on whichever document the author wrote it in, read from both
    by every reader. `luria repair` drops a second copy of an edge stored on
    both documents, keeping the one in the document whose code sorts first.

    `complete` opts a relation out of that, for a record whose readers open
    the files themselves: the edge is written on both documents, `luria
    link --fix` writes the missing side, and a one-sided pair is the
    `one-sided-relations` finding. A derived side is never stored, so a
    directed pair cannot be complete.

    `many` says the field holds a list of codes rather than one. Without it
    a list was stringified and its first code checked, the rest ignored —
    structured input coerced to prose and half-read, with no finding. A
    scalar field given a list is now a finding; a plural field checks and
    resolves every element, and each becomes an edge (#141).

    `invariant` names the field both ends of the relation must share a value
    in — the assertion `A extends B` makes and never spells out. It lives
    here, on the relation, rather than only on a chain, because the assertion
    is a property of the relation itself: a chain adds transitivity and a
    rendered page, neither of which a relation needs in order to mean
    something. Declaring it here is also the only way to assert it over a
    relation that crosses schemes, since a chain may not (ADR-106, #272).

    `explain` asks the body to account for every code the field holds, at
    one of two strengths. `cited` (`true` is accepted and means the same)
    asks that the body cite each code somewhere outside a reference entry,
    and takes the citation as serving the relation. `stated` also asks that
    each citation carry a `ref::` statement of the relation. A code the body
    never explains is `unexplained-relations`, a report and not a fix,
    because the explanation is prose only a person can write (#333, ADR-123).

    `scheme` names one scheme or a list of them: a relation whose legitimate
    targets span several families — a claim resting on a paper or a case, a
    boundary overriding a practice or another boundary — is one relation, and
    a field per target family would put the type system's job in the field
    name (#160). A code passes if it belongs to any scheme named. A converse
    is then a field of the same name on every one of them, each naming this
    scheme back, and a chain still refuses the relation unless its only
    target is the chain's own scheme."""
    field: str
    # Every scheme whose codes the field may hold, in declared order; a
    # single string in `luria.yaml` is a tuple of one.
    scheme: tuple[str, ...]
    required: bool = True
    many: bool = False
    converse: str = ""
    # This side of a converse pair is computed, never stored — see above.
    derived: bool = False
    # This relation is written on both documents and `luria link --fix`
    # keeps the copies in step (ADR-174). Off by default: an edge is stated
    # once, and every reader gets its reverse by querying.
    complete: bool = False
    # The field both ends must hold a value in — see the class docstring.
    # Unset asserts nothing, which is the default because most relations
    # assert no shared field.
    invariant: str = ""
    # What a relation IS, as data rather than as a TOML comment nothing could
    # render, quote or scaffold from (#254). The same two keys a vocabulary
    # value carries, for the same reason: `label` is what a view calls it,
    # `blurb` is what it means.
    label: str = ""
    blurb: str = ""
    # When the requirement applies, if not always (see `RequiredWhen`).
    required_when: RequiredWhen | None = None
    # When the field may not be written at all — the same condition, the
    # opposite sense (ADR-125, #191).
    forbidden_when: RequiredWhen | None = None
    # How strongly the body must account for each code the field holds
    # (#333). Two strengths, because they ask for different things:
    #
    # - `cited` (or `true`) — the body cites the code somewhere, and the
    #   citation is taken to serve the relation. What it catches is the
    #   relation nothing in the prose mentions, which is where an
    #   explanation is missing.
    # - `stated` — each citation also carries the relation explicitly, as a
    #   `<!-- ref::extends: X -->` statement (or the `[[extends::X]]`
    #   shorthand) beside it, or a statement with a reason.
    #
    # Off by default, because a relation's justification is prose a person
    # writes, and a record that never asked for it would otherwise meet a
    # finding per edge.
    explain: str = ""
    # Whether a view groups documents by this field, a page per target, the
    # way it groups by a vocabulary field. A vocabulary is a shorthand for a
    # tiny scheme; once a record needs more than a value can carry, the
    # vocabulary is promoted to a scheme and the field that drew from it
    # becomes a reference — and the views it had must not be the price.
    # Off by default: most relations (`extends`, `superseded_by`) are not
    # taxonomies, and a page per target for each would be noise. Naming the
    # field as the scheme's `axis` groups it too.
    group: bool = False


@dataclass(frozen=True)
class Vocabulary:
    """A frontmatter field backed by a scheme-local controlled vocabulary
    (ADR-076):

        schemes:
          SCENE:
            fields:
              worlds:
                vocabulary: worlds
                many: true
                default:            # the effective value when absent
                - B

    `fields` is the table a field's shape and type are declared in; today
    `vocabulary` is the one type it takes, and `requires` and `references`
    remain the spellings for the other two kinds until they consolidate
    here. The values file is shaped like `tags.yaml`. Closed: a value
    outside the file is a finding. `required` (default false) and `default`
    are exclusive — a field with a default is never absent, so `required`
    would say nothing."""
    # The frontmatter key, and the vocabulary (file stem) it draws from.
    # Usually the same word; `world:` backed by `worlds.yaml` is the other.
    field: str
    name: str
    # What this vocabulary IS, as data rather than as a comment nothing could
    # render (ADR-109, #279). A value already carries `label` and `blurb`, and so does
    # a relation (#254); the set they belong to carried neither, so a reader
    # could learn what `training-optimization` means and not what the axis it
    # sits on is for. `label` is what a view calls it, `blurb` is what it
    # means — the same pair, for the same reason, one level up.
    #
    # Distinct from `alert`, which is what the vocabulary says when a rule
    # about it FIRES. This is what it is at rest.
    label: str = ""
    blurb: str = ""
    # The values, resolved from the central `vocabularies:` table at load.
    # Was a Path to `<name>.yaml` beside the records (ADR-098).
    values_by_name: dict[str, dict] = dcfield(default_factory=dict)
    # The scheme whose documents are this vocabulary's terms, when it is
    # sourced (ADR-156): the field is then also a relation to them, read by
    # the graph, patterns and chains as a reference field is. "" otherwise.
    source: str = ""
    many: bool = False
    required: bool = False
    # Normalised to a tuple of values whatever the shape declared; None when
    # absence is a meaningful state rather than a spelling of the default.
    default: tuple[str, ...] | None = None
    # Whether a value outside `values_by_name` is a finding. Closed is the
    # default and the case ADR-076 was built for. OPEN is what `tags` needed
    # and ADR-054 deferred: the declaration supplies order, label and blurb
    # for the values a project has an opinion about, and adding a new one
    # stays an edit to a document rather than to the config.
    closed: bool = True
    # Prose a closed-set violation prints after the values (ADR-108, #273). A closed
    # vocabulary's message reads as "this value is not allowed", when the
    # project often means "this value is not declared YET, and declaring it
    # is the move". Only the record knows which, so only the record can say:
    #
    #     vocabulary: topics
    #     closed: true
    #     alert: >-
    #       Closed so every tag is one somebody chose, not because the list
    #       is finished — add a value here rather than reaching for the
    #       nearest wrong one.
    #
    # Attached to the vocabulary rather than the field so it rides the one
    # rule it describes. A guard whose message teaches the wrong lesson
    # costs more than the typo it catches.
    #
    # `alert`, not `note` or `warning`: luria already grades findings as
    # warnings and violations, so a key called `warning` would read as a
    # severity dial rather than as the sentence printed when the rule fires,
    # and this message rides a violation (#273 review).
    alert: str = ""
    # When the requirement applies, if not always (see `RequiredWhen`).
    required_when: RequiredWhen | None = None
    # When the field may not be written at all (ADR-125, #191).
    forbidden_when: RequiredWhen | None = None


# Path → ((mtime_ns, size), number). Keyed on the stat rather than reset
# explicitly: a write bumps mtime, so the entry expires on its own.
_NUMBER_CACHE: dict[Path, tuple[tuple[int, int], int | None]] = {}

# Directory → ((mtime_ns, size), numbered, temporary). The same bargain
# `_NUMBER_CACHE` takes, a directory up: a document added, removed or renamed
# moves its directory's mtime, and that is exactly when the SET of documents
# changes. A rewrite that leaves the set alone does not move it and does not
# need to — the number itself is cached on the file's own mtime, just below.
#
# Cached because the glob was not: `number_of` says "this is the hot path —
# `documents()` runs on every lint, index and link pass", and the inner call
# was cached while the walk and sort around it were not. Profiled serially
# (`LURIA_JOBS=1`), one lint over a 726-document record called `documents()`
# 24,960 times and spent 161 of 239 seconds inside it. The listing is the
# second half of ADR-103: one reader for a document, and one walk for the
# directory it came from.
_LISTING_CACHE: dict[Path, tuple[tuple[int, int],
                                 dict[int, Path], dict[str, Path]]] = {}


def forget_documents() -> None:
    """Drop the directory listings — for a writer that outruns mtime
    resolution, and for tests that rewrite a fixture faster than the
    filesystem can distinguish."""
    _LISTING_CACHE.clear()

# `number:` is an integer on a line of its own, so it can be read without a YAML
# parse of the whole document — this runs once per file per lint, and the
# frontmatter of a scaffolded document is mostly comments.
_NUMBER_RE = re.compile(r"^number:[ \t]*(\d+)[ \t]*$", re.M)


def _declared_number(path: Path) -> int | None:
    """The `number:` a document's frontmatter declares, or None.

    Read out of the frontmatter block only: a `number:` in the body is prose
    about identity, not a claim to one — and it does occur there, so the
    block boundary is what makes the field readable without a YAML parse."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 3)
    if end == -1:
        # Unterminated frontmatter is no frontmatter, which is what
        # `parse_frontmatter` decides too — searching on would read the body,
        # and a `number:` in the body is prose about identity, not a claim to one.
        return None
    m = _NUMBER_RE.search(text[4:end + 1])
    return int(m.group(1)) if m else None


# prefix → the regex that reads its codes. `ref_status.scan` asks a scheme for
# both of these once per line, per scheme, per file: one `luria lint` over this
# repository touched `pattern` 911,410 times and `temp_pattern` 912,206. They
# were properties that rebuilt an f-string and called `re.compile` on each of
# those accesses. `re` memoizes internally so it was not 1.8M compilations, but
# it was that many interpolations and cache probes on the lint's hottest loop.
#
# Cached here rather than on the instance, deliberately. `Scheme` is frozen and
# `functools.cached_property` does work on a frozen dataclass — it writes
# straight into `__dict__`, around the blocked `__setattr__` — but on Python
# 3.11, which this package still supports, it takes a per-attribute lock, and
# this is read from `parallel.pmap`'s thread pool. A module-level `lru_cache` is
# lock-free on the fast path. It is also keyed on the prefix rather than the
# scheme because `Scheme` is frozen but NOT hashable: it carries dict fields, so
# an `lru_cache` over the instance would raise the first time it was called.
@lru_cache(maxsize=None)
def _code_pattern(prefix: str) -> re.Pattern:
    return re.compile(rf"\b{prefix}[- ](?P<num>\d{{1,4}})\b")


@lru_cache(maxsize=None)
def _temp_pattern(prefix: str, tail: str) -> re.Pattern:
    return re.compile(rf"\b{prefix}-(?P<tail>{tail})\b")


@dataclass(frozen=True)
class Scheme:
    """A family of referable documents — `ADR-012`, `RFC-7`, `SPEC-3`.

    Luria ships with one, and knowing that one is not built in is the point:
    the annotation vocabulary says `inactive-ok`, not `adr-ok`, and a code
    carries its prefix, so a second scheme is an entry here (ADR-006).

    `title` and `blurb` say what the family IS (ADR-109, #279) — `Journal` already
    carries exactly that pair and a scheme is the same shape of thing, a
    stream of documents with a rendered index. The pairing is deliberate and
    is the rule this repository now follows: a thing that renders its own
    page takes `title` + `blurb`, and a thing named INSIDE a scheme — a
    vocabulary, a group, a field, a relation — takes `label` + `blurb`.
    Without it, `docs/record.md` could say a scheme's codes look like
    `LIT-001` and not what a `LIT` is."""
    prefix: str
    dir: Path
    title: str = ""
    blurb: str = ""
    # The retirement role (the ADR on explicit relations): `successor`
    # names a reference the scheme declares, unset unless luria.yaml sets
    # it. WHICH statuses retire a document is that reference's
    # `required_when`, not a word luria reads (ADR-167).
    successor: str = ""
    # The declared reference naming what shaped a document, which the
    # index renders as "shaped by …" (ADR-012). A role like `successor`:
    # it names a reference the scheme declares, and is unset unless set.
    influence: str = ""
    # A second spelling this scheme's documents answer to, rendered from each
    # document's own frontmatter (#219):
    #
    #     alias = "LIT-{authors[0]}-{year}-{number}"
    #
    # Recovers an identifier a reader can interpret without a lookup, which
    # is what a record gives up when it adopts sequential codes. Include
    # `{number}` and collisions are impossible by construction; leave it out
    # and the lint reports the two documents that landed on one spelling.
    # Unlike `formerly:`, the fixer leaves a rendered alias alone — the point
    # is to keep it written.
    alias: str = ""
    # How luria renders this scheme, if it does: "document" concatenates the
    # bodies into one page — right when the set is read as a whole, which is
    # what a principles doc is (ADR-012). Unset, luria renders nothing: an
    # index of the documents and a page per value are mantle's (views.yaml,
    # ADR-171), and `render: index` is refused (`rendering_keys`).
    render: str = ""
    # Where the generated view lands. For `render = "document"` this is the
    # assembled page itself; for `render = "index"` it is the directory the
    # index and its tag pages render into. Unset means the view renders beside
    # the sources — the collocated shape every project had before the
    # read/write boundary existed (ADR-021), kept so adoption never starts
    # with a move. Omission genuinely unsets it for every scheme, the shipped
    # `ADR` included: a declared `schemes` family replaces the defaults
    # rather than merging into them (ADR-047), so there is nothing left to
    # inherit the key from.
    output: Path | None = None
    # Where a CITATION of one of this scheme's codes points. Only a
    # `render = "document"` scheme has the choice: its sources have two
    # addresses, their own files and an anchor in the page they assemble into.
    #
    #   "page" — the cited document's own file. Right where a section read
    #            out of its context reads oddly, and where a reader following
    #            a citation wants the one document rather than the set.
    #
    #            This key's original reason was wrong and is worth recording:
    #            it said the anchors "are raw HTML that a publisher is free to
    #            drop, and Quartz does". Quartz does not — the `<a>` is in the
    #            published HTML. What it did was emit `name` where a
    #            single-page app can only find `id`, so the fragment was
    #            unreachable by the router and reachable by every other means,
    #            including the repository a contributor checks it in. The
    #            generator emits `id` now (ADR-099). `cite` keeps its
    #            other reason, which was always the real one.
    #   "view" — `output#anchor`, the assembled page. What every project did
    #            before this key, and right where the set is meant to be read
    #            in order and a section out of its context reads oddly.
    #
    # UNSET MEANS "what this scheme already does" — "view" for a document
    # scheme, "page" for an index scheme, which has no second address. So the
    # key changes nothing until a project sets it.
    #
    # The default is not "page" everywhere, and that is not timidity: a page
    # target is only the better one once the sources ARE pages, and a document
    # scheme's sources are not published. Defaulting to "page" today would
    # send those citations out to the repository instead of into the site —
    # measured on `examples/constitution`, 0 such links become 15, which
    # `tests/test_examples.py::test_every_example_stages_its_own_site` asserts
    # against by name.
    cite: str = "view"
    # When this scheme's numbers are assigned (ADR-049). "filing" is today's
    # behaviour: `luria new` takes the next free number on the spot — right
    # for a single-writer record, and a distributed claim on a global counter
    # the moment branches are concurrent. "merge" issues a temporary code
    # unresolved-ok: ADR-tmp47fje — ADR-049's example of the shape
    # instead (`ADR-tmp47fje`, visibly provisional and never a number), and
    # `luria concretize` — run wherever merges serialize — assigns the real
    # numbers in merge order and records each temporary code as a permanent
    # `aka:` alias.
    allocate: str = "filing"
    # Whether a title in this scheme must avoid `lint.narrow_terms`.
    # False everywhere by default, including for the shipped ADR scheme: a
    # decision is *about* something specific and naming it is correct. A
    # scheme whose documents claim to transfer — principles, values — is where
    # this earns its keep.
    titles_generalize: bool = False
    # How this scheme's documents write their H1, as a template over
    # `{code}` and `{title}` (#405). The default keeps the code, as every
    # record has; `"{title}"` drops it, which the lint accepts because the
    # property it guards is the H1's agreement with `title:`, not the prefix.
    # `luria new` derives the heading from this, so a scaffold matches the
    # record's own form.
    heading: str = "{code}: {title}"
    # Frontmatter fields this scheme demands beyond the standard set. What
    # makes a CROSS-SCHEME move safe to automate (ADR-040): `luria migrate`
    # moves the file, and the document then fails lint until a human supplies
    # what the target scheme's template would have prompted for. The machinery
    # relocates a document; only a person can vouch that it belongs.
    requires: tuple[str, ...] = ()
    # Which of this scheme's values may appear together (see `TagGroup`),
    # flattened across every field that declares `groups:`. Empty for every
    # scheme that declares none, which is the unconstrained behaviour every
    # project has today.
    tag_groups: tuple[TagGroup, ...] = ()
    # The NAME of the vocabulary behind `status` — DERIVED from
    # `fields.status.vocabulary` rather than declared beside it, because
    # `status` is a field like any other and a second key could disagree with
    # the field (ADR-098). `tags_vocab` is the same, off `axis`.
    statuses_vocab: str = ""
    # Which of this scheme's fields is its primary taxonomy: the field whose
    # values head the index under `{categories}` and get a page each. A
    # rendering choice about the scheme — one project's axis is `tags`,
    # another's is `worlds` — so it is named here and assumed nowhere. Empty
    # means the scheme has no taxonomy and renders none.
    axis: str = ""
    # The central table, threaded in so a scheme can answer for its own words
    # without every caller reaching back through `current()`.
    vocab_values: dict[str, dict] = dcfield(default_factory=dict)
    # Several fields of which an entry must carry some (see `FieldGroup`):
    # `schemes.X.field_groups.NAME`. What `requires` cannot say —
    # that any of these satisfies the need, and the need has a name.
    field_groups: tuple[FieldGroup, ...] = ()
    # Frontmatter fields that hold a code from another scheme, by field name:
    # `source = { scheme = "LIT", required = true, many = false }`. `requires`
    # says a field is present; this says what it means, and whether it holds
    # one code or a list of them.
    references: tuple[Reference, ...] = ()
    # Frontmatter fields backed by a controlled vocabulary (see
    # `Vocabulary`): `schemes.X.fields.NAME` with `vocabulary =
    # "V"`, values in `V.yaml` beside the records. The third instance of
    # what `statuses.yaml` and `tags.yaml` already are.
    vocabularies: tuple[Vocabulary, ...] = ()
    # Fields declared in the same table with no vocabulary: any truthy value,
    # carrying when the requirement applies (`PlainField`, #170).
    plain_fields: tuple[PlainField, ...] = ()
    # Fields computed from another field rather than written (`derive.Derived`,
    # #216). Resolved onto a document's frontmatter wherever one is read, so a
    # derived field is an ordinary field to everything downstream — and a
    # written one is a finding, because it has a source and this is not it.
    derived: tuple = ()
    # Why this scheme's records all sharing one status is deliberate rather
    # than a dead enforcement mechanism (#104). The `inert-status` check is the
    # one judgment call in luria with no acknowledgement — every other has an
    # `inactive-ok:`-style comment carrying a reason, and this finding is about
    # a *scheme*, so it has no site to comment at. Setting this is that
    # acknowledgement: the row stops being a finding and the reason renders in
    # its place, so a reader still sees that nobody is being judged and why.
    # A reason is mandatory for the same purpose it is mandatory in a
    # directive — silence that carries no argument is indistinguishable from
    # an oversight.
    uniform_ok: str | None = None
    # The share of records at one status above which the field stops carrying
    # information. 1.0 — the default — is the original rule: report only when
    # EVERY record agrees, on the argument that a corpus whose claims all
    # survive is legitimate and one retirement proves a judgement is being
    # made. That argument holds for a young or genuinely stable scheme and
    # fails for a large one: a registry at 133/144 `Active` has a 92% prior
    # before you read a status, and eleven exceptions are enough to silence
    # the check permanently while a quarter of its entries go unexamined.
    # Lowering this asks the sharper question — is the vocabulary *exercised*
    # — and is opt-in because the answer is a matter of what a scheme is for.
    uniform_share: float = 1.0

    @property
    def view(self) -> Path:
        """The directory an index-rendered scheme's view lives in."""
        return self.output or self.dir

    @property
    def index_path(self) -> Path:
        return self.view / "README.md"

    @property
    def grouped_fields(self) -> tuple[str, ...]:
        """Every field whose values a view groups by, axis first.

        The declared vocabularies, plus the axis when it declares none — a
        scheme may head its index with a field it has not enumerated, which
        is the ordinary starting point and what `luria init` scaffolds. One
        definition, because three places need the same answer: which
        directories the generator owns, which are exempt from the docs
        index, and which paths are generated (ADR-098)."""
        # Axis first wherever it is declared, because it heads the index:
        # the `fields:` table is written in whatever order reads best, and
        # that is not an answer about which taxonomy comes first.
        named = [v.field for v in self.vocabularies if v.field != self.axis]
        named += [r.field for r in self.references
                  if r.group and r.field != self.axis]
        return tuple(([self.axis] if self.axis else []) + named)

    @property
    def tag_dir(self) -> Path:
        """Where the axis's per-value pages render. `<view>/<axis>/`, so a
        scheme whose axis is `tags` keeps the path it has always had."""
        return self.view / (self.axis or "tags")

    def vocab_dir(self, field: str) -> Path:
        """Where a grouped field's per-value pages render — the axis's among
        them, since it is a declared field like any other (ADR-098).

        Keyed on the FIELD, not on the vocabulary's name: a name is a config
        detail and a published path is not, so sharing a vocabulary between
        two schemes — or renaming one — must not move anybody's pages
        (ADR-098). Two schemes naming one vocabulary still render their
        own pages, under their own views.
        """
        return self.view / field

    # The stub and the tag metadata are *authored*, so they live with the
    # sources — the view directory holds only what the generator wrote, which
    # is what lets the lint call anything else in it an error (ADR-021).
    @property
    def stub(self) -> Path:
        return self.dir / "README.stub"

    @property
    def axis_field(self):
        """The `Vocabulary` behind `axis`, or None when there is no axis."""
        return next((v for v in self.vocabularies if v.field == self.axis),
                    None)

    @property
    def tags_vocab(self) -> str:
        """The NAME of the vocabulary behind the axis, for a finding to cite."""
        v = self.axis_field
        return v.name if v else ""

    @property
    def tags(self) -> dict[str, dict]:
        """This scheme's axis vocabulary, by value."""
        v = self.axis_field
        return dict(v.values_by_name) if v else {}

    @property
    def statuses(self) -> dict[str, dict]:
        """This scheme's status vocabulary, by value."""
        return dict(self.vocab_values.get(self.statuses_vocab) or {})

    @property
    def pattern(self):
        return _code_pattern(self.prefix)

    # Kept as a class attribute because every regex here composes it with a
    # prefix; the definition and the predicate both live at module level.
    TEMP_TAIL = TEMP_TAIL

    @property
    def temp_pattern(self):
        return _temp_pattern(self.prefix, self.TEMP_TAIL)

    def temp_of(self, path: Path) -> str | None:
        """The temporary tail a filename carries, or None if it isn't one."""
        m = re.fullmatch(rf"{self.prefix}-({self.TEMP_TAIL})\.md", path.name)
        return m.group(1) if m else None

    def temp_documents(self) -> dict[str, Path]:
        """Tail → path for every temporary document awaiting concretization."""
        return self._listing()[1]

    def _listing(self) -> tuple[dict[int, Path], dict[str, Path]]:
        """(numbered, temporary) for this scheme's directory, read once.

        Both questions are answered from one walk, because they were two
        walks of the same directory and neither was cached."""
        try:
            st = self.dir.stat()
        except OSError:
            return {}, {}
        key = (st.st_mtime_ns, st.st_size)
        hit = _LISTING_CACHE.get(self.dir)
        if hit is not None and hit[0] == key:
            return hit[1], hit[2]
        numbered: dict[int, Path] = {}
        temps: dict[str, Path] = {}
        for path in sorted(self.dir.glob("*.md")):
            tail = self.temp_of(path)
            if tail is not None:
                temps[tail] = path
                continue
            number = self.number_of(path)
            if number is not None:
                numbered.setdefault(number, path)
        numbered = dict(sorted(numbered.items()))
        _LISTING_CACHE[self.dir] = (key, numbered, temps)
        return numbered, temps

    def code(self, number: str | int) -> str:
        return f"{self.prefix}-{int(number):03d}"

    def filename(self, number: str | int) -> str:
        """`ADR-013.md` — the file is named for the code and nothing else.

        The title lives in the frontmatter, where a correction costs an edit
        rather than a rename plus every link that pointed at the old name
        (ADR-013)."""
        return f"{self.code(number)}.md"

    def number_of(self, path: Path) -> int | None:
        """This document's identity: its `number:`, or the one its filename carries.

        The frontmatter wins, because that is where identity lives (#219).
        The filename is the fallback and the witness — a record written
        before `number:` existed still reads, and `luria repair` populates the
        field from the path it already asserts, which is how a project
        migrates without anyone typing a number.

        Cached on (mtime, size) rather than reset by hand: every writer of a
        document bumps its mtime, so the cache invalidates itself and no
        caller has to remember. Reading the field costs a parse, and this is
        the hot path — `documents()` runs on every lint, index and link
        pass."""
        try:
            st = path.stat()
        except OSError:
            return self.number_in_name(path)
        key = (st.st_mtime_ns, st.st_size)
        hit = _NUMBER_CACHE.get(path)
        if hit is not None and hit[0] == key:
            return hit[1]
        held = _declared_number(path)
        found = held if held is not None else self.number_in_name(path)
        _NUMBER_CACHE[path] = (key, found)
        return found

    def number_in_name(self, path: Path) -> int | None:
        """The document number a filename carries, or None if it isn't one.

        Deliberately tolerant of a trailing slug: `adr-010-some-title.md` is
        what most projects arrive with, and refusing to read them would make
        adoption a rename-everything-first proposition. Luria *writes* the short
        form and *reads* both."""
        m = re.fullmatch(rf"{self.prefix}-0*(\d+)(?:-[^/]*)?\.md", path.name,
                         re.IGNORECASE)
        return int(m.group(1)) if m else None

    def documents(self) -> dict[int, Path]:
        """Number → path for every document in this scheme, ascending.

        The one place a scheme directory is read. Five copies of this glob had
        accumulated, each with its own regex — the drift DP-4 names, harmless
        only for as long as the filename shape never changed."""
        return self._listing()[0]


# The shipped URI templates, per name and per construction shape. GitHub's
# blob/raw pairing lives HERE, as data — not as a regex that parses a rendered
# URL back apart. A different forge is a different pair of templates in a
# remote's `uris` table; teaching Luria a new forge builtin would be one more
# entry, and both are the same kind of thing.
_BLOB = "https://github.com/{repo}/blob/{ref}"
_RAW = "https://raw.githubusercontent.com/{repo}/{ref}"
_DEFAULT_URIS: dict[str, dict[str, str]] = {
    "read": {"document": _BLOB + "/{document}#{anchor}",
             "file": _BLOB + "/{dir}/{filename}"},
    "bytes": {"document": _RAW + "/{document}",
              "file": _RAW + "/{dir}/{filename}"},
}


def _fold_uris(spec: dict, where: str) -> dict[str, str]:
    """A table's `uris` plus its sugar spellings, as one dict.

    `url` and `pin_url` ARE `uris.read` and `uris.bytes` — the short names
    for the two relations Luria itself consumes. Folded at load so exactly
    one structure answers at render time (DP-4); setting both spellings to
    different values is a config error rather than a silent winner."""
    declared = {str(k): str(v) for k, v in (spec.get("uris") or {}).items()}
    for sugar, uri_name in (("url", "read"), ("pin_url", "bytes")):
        value = spec.get(sugar, "")
        if not value:
            continue
        if declared.get(uri_name, value) != value:
            raise ValueError(
                f"luria.yaml: {where} sets both `{sugar}` and "
                f"`uris.{uri_name}` — they are one setting; keep either")
        declared[uri_name] = value
    return declared


def _code_title_template(where: str, raw, what: str) -> str:
    """A template over `{code}` and `{title}`, checked: it must place
    `{title}`, and may use `{code}` and nothing else, since those are the only
    values it is written from (#405). `what` names the thing it writes."""
    if raw is None:
        return "{code}: {title}"
    template = str(raw)
    names = set(re.findall(r"{([^{}]*)}", template))
    if "title" not in names:
        raise ValueError(f"{where}: {template!r} has no `{{title}}` — the "
                         f"{what} repeats the title, so it has to place it")
    if strangers := sorted(names - {"code", "title"}):
        raise ValueError(f"{where}: {template!r} uses "
                         f"{', '.join('{' + s + '}' for s in strangers)} — a "
                         f"{what} is written from `{{code}}` and `{{title}}` only")
    return template


def _heading_template(prefix: str, raw) -> str:
    """A scheme's `heading:` template (#405, part 2)."""
    return _code_title_template(f"luria.yaml: schemes.{prefix}.heading", raw,
                                "heading")


@dataclass(frozen=True)
class RemoteScheme:
    """How one of a remote's code families constructs (ADR-023).

    A remote is not one directory of files — it is a project, and different
    schemes in it have different shapes. Each entry names one construction:

        remotes:
          SG:
            schemes:
              ADR:
                dir: docs/decisions       # file per code
              DP:
                document: docs/design-principles.md  # sections of one file…
                anchor: "dp-{number}"                # …at stable anchors

    `anchor` defaults to the prefix lowercased plus the number — `dp-18` —
    which is the anchor shape Luria's own document render emits, so a remote
    on current conventions needs only the `document` line. A `url` template
    overrides both, and a `uris` table names further relations for this
    family alone — both with the full template vocabulary (see `Remote`)."""
    prefix: str
    dir: str = ""
    document: str = ""
    anchor: str = ""
    url: str = ""
    # Where this scheme's *stable bytes* live, for content pins — same
    # substitutions as `url`. Declared, not derived: only the project can vouch
    # that a URL serves content rather than a page around it (#135).
    pin_url: str = ""
    # Content-pin every cited reference in this scheme (#135): `luria remotes
    # --pin` endorses them all, and `luria lint` reports any cited code the
    # lockfile has not endorsed yet — the endorsement is of the code family
    # as a body of knowledge, not of one citation at a time.
    pin: bool = False
    # Named URI templates for this code family — `[….schemes.Y.uris]`. The
    # general form of `url` and `pin_url`, which are its `read` and `bytes`
    # entries; populated at load with the sugar folded in (`_fold_uris`).
    uris: dict[str, str] = dcfield(default_factory=dict)

    def anchor_for(self, number: int) -> str:
        template = self.anchor or f"{self.prefix.lower()}-{{number}}"
        return template.format(number=number, prefix=self.prefix)


@dataclass(frozen=True)
class Remote:
    """Another project's record, cited from this one.

    A reference to it composes the remote's prefix with the foreign scheme's
    own code — `LU-ADR-013` — so the namespace is explicit at the point of use
    and nothing has to guess which project an unprefixed code meant (ADR-016).

        remotes:
          LU:
            name: luria
            repo: dmarx/luria           # GitHub owner/name
            ref: main                   # branch or tag the links point at
            dir: record/decisions.d     # where its decisions live
            url: "https://…/{code}.md"  # optional: overrides construction

    Everything but `repo` (or `url`) has a default, because the defaults are
    Luria's own conventions — a remote that uses them needs one line. A code
    family with a different shape gets a `schemes` entry (`RemoteScheme`),
    which wins over these remote-level settings for its own prefix.

    A remote need not hold a Luria-shaped record at all (ADR-024). Give it a
    `uid` pattern and its references are the prefix, the delimiter and
    whatever the pattern matches — an arxiv id, a ticket key — constructed
    through the `url` template, which can index the uid's capture groups by
    position:

        remotes:
          ARXIV:
            uid: '(\\d{4})[.:](\\d{4,5})'
            url: https://arxiv.org/abs/{1}.{2}   # {0}/{uid} is the whole tail

    A `pin_url` template names where the remote's *stable bytes* live, which
    is what lets `luria remotes --pin` endorse content that has no GitHub
    file behind it (#135) — arXiv's e-print archive is the paper where its
    abstract page is a rendering:

        remotes:
          ARXIV:
            pin_url: "https://arxiv.org/e-print/{1}.{2}"

    Both are the short names of a general table: a code relates to a SET of
    named URIs, each through a template over one vocabulary — {code},
    {number}, {prefix}, {repo}, {ref}, {dir}, {document}, {anchor}, and
    {filename}, which the discovered lockfile map fills. `url` is
    `uris.read`, `pin_url` is `uris.bytes`, and a relation Luria does not
    ship yet is one more name:

        remotes:
          LU:
            uris:
              bytes: "https://gitlab.example/{repo}/-/raw/{ref}/{dir}/{filename}"
              history: "https://github.com/{repo}/commits/{ref}/{dir}/{filename}"

    GitHub's blob/raw pair is simply the shipped default pair of `read` and
    `bytes` templates for a remote with a `repo` — a different forge is a
    different pair of lines, not a different subsystem."""
    prefix: str
    repo: str = ""
    # Where the remote's *issues* live. Defaults to the GitHub convention for
    # a remote with a `repo`, and stays empty for one reached by a `url`
    # template alone — an arXiv identifier or a ticket key has no tracker, and
    # guessing one would put the silent wrongness of #194 in a new place.
    issue_url: str = ""
    ref: str = "main"
    dir: str = "record/decisions.d"
    name: str = ""
    url: str = ""
    # The delimiter between the prefix and the rest of the reference. "-" is
    # the convention; a project whose uids themselves contain hyphens can move
    # it out of the way.
    delim: str = "-"
    # A regex for the reference's tail. Unset means the Luria shape — a scheme
    # code like `ADR-032`, normalised and constructed through the machinery
    # below. Set, the tail is an opaque identifier: matched exactly, never
    # normalised, constructed only through the `url` template.
    uid: str = ""
    # Where this remote's stable bytes live, for content pins (#135) — same
    # substitutions as `url`. `url` is where a *reader* lands; this is what a
    # pin *hashes*, and they differ whenever the reader's page is a rendering
    # (an arXiv abstract, a ticket view) whose markup churns under identical
    # content. Declared rather than derived, because only the project can
    # vouch that a URL is content-stable; unset, only a GitHub file
    # construction can be pinned.
    pin_url: str = ""
    # Content-pin every cited reference to this remote (#135). Set here it
    # covers the whole namespace; set on one of the remote's schemes, just
    # that code family. Registration in config rather than per code, because
    # the judgement is per source: a record this project leans on is endorsed
    # as a body of knowledge, and one `luria remotes --pin` keeps the hashes
    # current while `luria lint` reports what is cited but not yet endorsed.
    pin: bool = False
    # Named URI templates — `remotes.X.uris`. A code relates to a SET
    # of URIs through one template vocabulary, and this table is where a
    # relation beyond the shipped two gets its name; `url` and `pin_url` are
    # sugar for its `read` and `bytes` entries, folded in at load.
    uris: dict[str, str] = dcfield(default_factory=dict)
    schemes: dict[str, RemoteScheme] = dcfield(default_factory=dict)

    @property
    def label(self) -> str:
        return self.name or self.repo or self.prefix

    def canon(self, tail: str) -> str:
        """The tail's one spelling. `ADR-32` and `ADR-032` name one document
        in a scheme-shaped remote; a uid is already exact and stays put."""
        if self.uid:
            return tail
        prefix, number = tail.rsplit("-", 1)
        return f"{prefix.upper()}-{int(number):03d}"

    def base(self, dir: str | None = None) -> str:
        """A directory in the remote, as a URL."""
        return (f"https://github.com/{self.repo}/blob/{self.ref}/"
                f"{self.dir if dir is None else dir}").rstrip("/")

    def scheme_for(self, code: str) -> RemoteScheme | None:
        return self.schemes.get(code.rsplit("-", 1)[0].upper())

    def link(self, code: str, filename: str | None = "") -> str:
        """The reader's URL for a foreign code — the `read` URI."""
        return self.uri("read", code, filename)

    def uri(self, name: str, code: str, filename: str | None = "") -> str:
        """Render the named URI for a code — the one place a code becomes a
        URL, whatever the relation's name.

        A code relates to a SET of URIs, not one: `read` is where a reader
        lands, `bytes` is what a content pin hashes (#135), and a project may
        declare further names ahead of a consumer. Every name renders through
        one template vocabulary — {code}, {number}, {prefix}, {repo}, {ref},
        {dir}, {document}, {anchor}, {filename} — so a new relation is a
        template, never a subsystem.

        Precedence for `read` is ADR-023's: the scheme's template, then the
        scheme's shape (a `document`'s anchored page, a `dir`'s file), then
        the remote's template, then the remote-level file construction. For
        every other name a declaration beats a derivation at either level
        (ADR-066), and a derived default exists only where `read` itself
        resolves by construction — a remote whose documents live behind a
        `url` template has told us nothing about where its bytes live, and a
        guessed raw URL would be a claim nobody made. A chosen template that
        cannot fill its variables renders "" rather than falling through:
        silent fallback would hide a misspelled variable behind a working
        convention (DP-1).

        `filename` carries the discovered-map contract (ADR-016): "" means
        never discovered (the code-only convention fills {filename}), a name
        means discovered, None means the map is authoritative and silent —
        {filename} is then unavailable, so any construction needing it
        renders "".

        A uid remote has exactly one rung per name — its own template, fed
        the whole tail as {0}/{uid} and its capture groups by position
        (ADR-024)."""
        if self.uid:
            return self._format(self.uris.get(name, ""), code)
        scheme = self.scheme_for(code)
        if name == "read":
            if scheme is not None and scheme.uris.get("read"):
                template = scheme.uris["read"]
            elif scheme is not None and scheme.document and self.repo:
                template = _DEFAULT_URIS["read"]["document"]
            elif scheme is not None and scheme.dir and self.repo:
                template = _DEFAULT_URIS["read"]["file"]
            elif self.uris.get("read"):
                template = self.uris["read"]
            elif self.repo:
                template = _DEFAULT_URIS["read"]["file"]
            else:
                return ""
        else:
            template = (scheme.uris.get(name, "") if scheme else "") \
                or self.uris.get(name, "") \
                or _DEFAULT_URIS.get(name, {}).get(self._construction(scheme), "")
        return self._render(template, code, scheme, filename) if template else ""

    def _construction(self, scheme: RemoteScheme | None) -> str:
        """How `read` constructs when no template governs it: "document",
        "file", or "" when a template (or nothing) answers instead. The only
        shapes whose other-name defaults are derivable rather than guessed."""
        if scheme is not None and scheme.uris.get("read"):
            return ""
        if scheme is not None and scheme.document and self.repo:
            return "document"
        if scheme is not None and scheme.dir and self.repo:
            return "file"
        if self.uris.get("read"):
            return ""
        return "file" if self.repo else ""

    def _render(self, template: str, code: str, scheme: RemoteScheme | None,
                filename: str | None) -> str:
        """One template, one vocabulary. A variable the remote cannot supply
        is simply absent, and a template that references it renders ""."""
        prefix, number = code.rsplit("-", 1)
        values: dict = {"code": code, "number": int(number), "prefix": prefix,
                        "ref": self.ref,
                        "dir": (scheme.dir if scheme is not None and scheme.dir
                                else self.dir)}
        if self.repo:
            values["repo"] = self.repo
        if scheme is not None and scheme.document:
            values["document"] = scheme.document
            values["anchor"] = scheme.anchor_for(int(number))
        if filename is not None:
            values["filename"] = filename or f"{code}.md"
        try:
            return template.format(**values)
        except (KeyError, IndexError):
            return ""

    def _format(self, template: str, code: str) -> str:
        """A uid template, fed the whole tail as {0}/{uid} and its capture
        groups by position (ADR-024)."""
        if not template:
            return ""
        m = re.fullmatch(self.uid, code)
        groups = m.groups() if m else ()
        return template.format(code, *groups, uid=code, prefix=self.prefix)

    def auto_pin(self, code: str) -> bool:
        """Whether config declares this code's content pinned (#135).

        `pin = true` on the remote covers its whole namespace; on one of its
        schemes, that code family. Declared per source rather than per
        citation, because that is where the judgement lives: a record this
        project leans on is endorsed as a body of knowledge."""
        if self.pin:
            return True
        scheme = None if self.uid else self.scheme_for(code)
        return bool(scheme and scheme.pin)


@dataclass(frozen=True)
class Fragment:
    """One fragment directory: where its pieces assemble to, and in what shape.

        fragments:
          record/changelog.d: CHANGELOG.md         # the append style
          record/changelog.d:                      # or, spelled as a mapping:
            file: CHANGELOG.md
            style: changelog

    `append` is the narrative shape: bodies oldest-first, inserted before the
    marker, so the marker stays at the end and the log reads top-down.
    `changelog` is the release shape: each collection is one dated batch,
    inserted right after the marker so the newest batch reads first, fragments
    newest-first within it. The shape is configuration because the fragment
    convention is the contract, not the collector (ADR-028) — the same
    directory-of-fragments serves either reading order."""
    target: Path
    style: str = "append"


def primary_tags(prefix: str, values: dict) -> frozenset[str]:
    """Terms this scheme may carry as a primary, from the vocabulary itself.

    A tag says which schemes it is a primary for, where the tag is defined:

        training-optimization:
          label: Training optimization
          primary_for: [LIT, SOTA]

    Without this a shared vocabulary has to be restated as a `tags` list per
    group, which is the same set of strings written a third and fourth time —
    and the copies drift, because nothing relates them. Measured on the record
    that motivated this: seven terms across four places, and the blurbs for
    the same tag already disagreed between two of them (ADR-060)."""
    found = set()
    for tag, meta in (values or {}).items():
        for named in (meta or {}).get("primary_for", ()) or ():
            if str(named).upper() == prefix.upper():
                found.add(str(tag))
    return frozenset(found)


@dataclass(frozen=True)
class VocabularyTable:
    """The nested shape of one entry in the central `vocabularies:` table.

    This exists so the set of keys a nested table may carry is a consequence
    of the declaration rather than a second list beside it. `alert` arrived on
    a vocabulary (#273) and the nested form arrived separately (#279); the
    first record to use both was refused, because the discriminator spelled
    the keys inline and nobody updated them when the dataclass grew a fourth
    (ADR-110, #281). A list that has to be edited in step with a dataclass is one that
    will not be — so there is no list, and `KEYS` below is read off the
    fields.

    It is a schema, not a carrier: `_vocabulary_tables` builds one and reads
    its attributes, so a field added here reaches both the discriminator and
    the metadata in the same edit."""
    label: str = ""
    blurb: str = ""
    # What the vocabulary says when a rule about it FIRES (#273), as against
    # `blurb`, which is what it is at rest.
    alert: str = ""
    # The values. Named `terms` rather than `values` (#282 review): a
    # controlled vocabulary has terms, and the old spelling collided with the
    # commonest thing a vocabulary's own values are called, which is what made
    # the ambiguity below worth a refusal in the first place.
    terms: dict[str, dict] = dcfield(default_factory=dict)
    # Or the terms are a scheme's documents, one per document, spelled by
    # its `slug` (`vocabulary_source.py`): `source: TOPIC`, or
    # `{scheme: TOPIC, key: slug, label: title, blurb: summary}` to name
    # the fields read. The values entries hold stay bare slugs.
    source: str | dict = ""

    KEYS: ClassVar[frozenset[str]]
    META: ClassVar[frozenset[str]]

    @classmethod
    def read(cls, table: dict) -> "VocabularyTable":
        """Build from a table already known to be nested."""
        return cls(**{k: table[k] for k in cls.KEYS if k in table})

    def meta(self) -> dict[str, str]:
        """What the set says about itself, which is everything but the terms."""
        return {k: str(getattr(self, k)).strip() for k in sorted(self.META)}


VocabularyTable.KEYS = frozenset(f.name for f in dcfields(VocabularyTable))
VocabularyTable.META = VocabularyTable.KEYS - {"terms"}


def _vocabulary_tables(raw: dict) -> tuple[dict, dict]:
    """The central `vocabularies:` table, split into values and the set's own
    description (#279).

    Two shapes, and the flat one is unchanged:

        topics:                       # every key is a value
          alpha: {label: Alpha, blurb: "..."}

        topics:                       # the set describes itself
          label: Topics
          blurb: the primary axis of both indexes
          terms:
            alpha: {label: Alpha, blurb: "..."}

    The nested form is recognised by a `terms:` key holding a mapping, which
    is what makes this additive: every config written before this reads
    exactly as it did. A vocabulary whose flat table has a VALUE named
    `terms` is the one ambiguous case, and it is refused rather than guessed
    at — silently reading a project's values as metadata would empty the
    vocabulary and report it as no violations."""
    values_by_name, meta = {}, {}
    for name, table in raw.items():
        name, table = str(name), dict(table or {})
        # Nested when the table says ONLY the things a nested table says.
        # Testing `isinstance(table["terms"], dict)` alone is not enough: a
        # value named `terms` carries `{label, blurb}`, which is also a
        # mapping, so a flat table holding one would read as nested and every
        # other value would vanish.
        #
        # The single unreachable spelling is a flat vocabulary whose ONLY
        # value is named `terms`, which reads as an empty nested table.
        # Nothing distinguishes those two from shape, and a one-value
        # vocabulary named after the key that holds terms is not a case
        # worth a third syntax.
        nested = (isinstance(table.get("terms"), dict)
                  and set(table) <= VocabularyTable.KEYS)
        if not nested and "terms" in table:
            raise ValueError(
                f"luria.yaml: vocabularies.{name} has a value named `terms`, "
                f"which is also the key that holds a nested vocabulary's "
                f"terms — write the whole table in the nested form "
                f"({', '.join(chr(96) + k + chr(96) for k in sorted(VocabularyTable.KEYS))})"
                f" so the two cannot be confused")
        if nested:
            declared = VocabularyTable.read(table)
            values_by_name[name] = dict(declared.terms)
            meta[name] = declared.meta()
        else:
            values_by_name[name] = table
    return values_by_name, meta


def _tag_groups(prefix: str, field: str, raw: dict,
                tag_values: dict | None = None) -> tuple[TagGroup, ...]:
    """Read one field's `groups:` tables.

    Validated here rather than at lint time: a misspelled rule is a config
    error, and a config error that surfaces as "no violations" is the quiet
    failure this whole feature exists to remove.

    A group that lists no `tags` derives its membership from the vocabulary's
    `primary_for` keys. That is still validated eagerly — an empty derivation
    is the same "constrains nothing" error as an empty list, and finding it at
    load keeps the promise above."""
    groups = []
    for name, spec in raw.items():
        rule = str(spec.get("require", "any"))
        if rule not in REQUIRE_RULES:
            raise ValueError(
                f"luria.yaml: schemes.{prefix}.fields.{field}.groups.{name} "
                f"has "
                f"require = {rule!r}; expected one of {list(REQUIRE_RULES)}")
        tags = frozenset(str(x) for x in spec.get("tags", ()))
        derived = False
        if not tags and tag_values:
            tags = primary_tags(prefix, tag_values)
            derived = bool(tags)
        if not tags:
            raise ValueError(
                f"luria.yaml: schemes.{prefix}.fields.{field}.groups.{name} "
                f"lists no `tags` and no value in this field's vocabulary "
                f"names {prefix} in its `primary_for`, so it constrains "
                f"nothing")
        groups.append(TagGroup(
            name=name, tags=tags, field=field, require=rule, derived=derived,
            alert=str(spec.get("alert", "")).strip(),
            label=str(spec.get("label", "")).strip(),
            blurb=str(spec.get("blurb", "")).strip(),
            excluded_by=frozenset(str(x) for x in spec.get("excluded_by", ()))))
    return tuple(groups)


def _field_groups(prefix: str, raw: dict) -> tuple[FieldGroup, ...]:
    """Read a scheme's `schemes.X.field_groups` tables. Validated at
    load like a tag group: a group naming no fields, or a rule that is not
    one, would surface as "no violations"."""
    groups = []
    for name, spec in raw.items():
        rule = str(spec.get("require", "at-least-one"))
        if rule not in FIELD_RULES:
            raise ValueError(
                f"luria.yaml: schemes.{prefix}.field_groups.{name} has "
                f"require = {rule!r}; expected one of {list(FIELD_RULES)}")
        fields = tuple(str(f) for f in spec.get("fields", ()))
        if not fields:
            raise ValueError(
                f"luria.yaml: schemes.{prefix}.field_groups.{name} lists no "
                f"fields, so it constrains nothing")
        groups.append(FieldGroup(name=str(name), fields=fields, require=rule,
                                 unique=bool(spec.get("unique", False)),
                                 label=str(spec.get("label", "")).strip(),
                                 blurb=str(spec.get("blurb", "")).strip()))
    return tuple(groups)


def spelled(prefixes) -> str:
    """Schemes as a sentence names them: `LIT`, `LIT or CASE`, `LIT, CASE or
    NOTE` — the words a finding uses for what a reference may hold."""
    names = list(prefixes)
    if len(names) <= 1:
        return "".join(names)
    return f"{', '.join(names[:-1])} or {names[-1]}"


CITE_TARGETS = ("page", "view")


def _words(value) -> tuple[str, ...]:
    """A list of words, or one bare word read as a list of one."""
    if not value:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(w) for w in value)


def _cite(prefix: str, spec: dict) -> str:
    """Read and check `schemes.X.cite`.

    Unset resolves to what the scheme already does, so the key is inert until
    a project sets it.

    Two refusals rather than one, because they are different mistakes. An
    unknown word is a typo; an EXPLICIT `cite = "view"` on an index scheme is
    a request that cannot be honoured — there is no assembled document to
    anchor into — and quietly resolving to the page anyway would answer a
    question the project did not ask (DP-1)."""
    render = str(spec.get("render", ""))
    # Unset resolves to the scheme's EXISTING behaviour, so adding this key
    # changes nothing for a project that does not set it.
    value = str(spec.get("cite") or ("view" if render == "document" else "page"))
    if value not in CITE_TARGETS:
        raise ValueError(
            f'luria.yaml: schemes.{prefix}.cite = "{value}" is not a target — '
            f'use "page" (the cited document\'s own file) or "view" '
            f'(an anchor in the document it assembles into)')
    if value == "view" and render != "document":
        raise ValueError(
            f'luria.yaml: schemes.{prefix} sets cite = "view" but is not '
            f'render = "document", so it assembles no view to anchor into — '
            f'drop the key, or set render = "document"')
    return value


# A document's prose, the text beneath its frontmatter: what `luria new --body`
# writes and the export's `documents.body` holds (ADR-117). A field by that
# name would be a second body beside the first, so none may take it.
BODY = "body"


def _refuse_body(where: str, field) -> None:
    if str(field) == BODY:
        raise ValueError(
            f"{where}: `{BODY}` is the document's prose, the text beneath its "
            f"frontmatter (`luria new --body`), so a field by that name would "
            f"be a second body beside it — rename the field")


def _references(prefix: str, raw: dict) -> tuple[Reference, ...]:
    """Read a scheme's `schemes.X.references` table."""
    found = []
    for field, spec in raw.items():
        if not isinstance(spec, dict) or not spec.get("scheme"):
            raise ValueError(
                f"luria.yaml: schemes.{prefix}.references.{field} needs a "
                f"`scheme` — it names which scheme's codes the field holds, "
                f"or a list of the schemes it may draw from")
        where = f"luria.yaml: schemes.{prefix}.references.{field}"
        _refuse_body(where, field)
        if str(field) == CITES:
            raise ValueError(
                f"{where}: `{CITES}` is the prose-citation hop a pattern "
                f"writes as `-[:{CITES}]->`, so a field by that name would "
                f"make one hop mean two things — rename the field")
        targets = _targets(where, spec["scheme"])
        # A relation is stated in prose as `<!-- ref::<field>: X -->` (#333),
        # and a directive's scope is a suffix on its name: a field ending in
        # one would read as a narrower statement of a different field.
        if str(field).endswith(("-block", "-file")):
            raise ValueError(
                f"{where}: a field name may not end in `-block` or `-file` — "
                f"`<!-- ref::{field}: … -->` would read as a scoped statement "
                f"of a different field")
        required = bool(spec.get("required", True))
        found.append(Reference(field=str(field),
                               scheme=targets,
                               required=required,
                               many=bool(spec.get("many", False)),
                               converse=str(spec.get("converse", "")),
                               derived=_flag(where, spec, "derived"),
                               complete=_flag(where, spec, "complete"),
                               label=str(spec.get("label", "")),
                               blurb=str(spec.get("blurb", "")),
                               invariant=str(spec.get("invariant", "")).strip(),
                               required_when=(when := _required_when(
                                   where, spec, required)),
                               forbidden_when=_forbidden_when(
                                   where, spec, required, when),
                               explain=_explain(where, spec),
                               group=bool(spec.get("group", False))))
    return tuple(found)


def _flag(where: str, spec: dict, key: str) -> bool:
    """A boolean key, refused when it is anything else: `derived: "no"`
    read as truthy would move every entry of a field its author meant to
    keep."""
    value = spec.get(key, False)
    if not isinstance(value, bool):
        raise ValueError(f"{where}.{key} must be true or false, "
                         f"not {value!r}")
    return value


def _targets(where: str, raw) -> tuple[str, ...]:
    """`scheme:` as the tuple of prefixes a reference may name (#160). A
    string is one; a list is several, each named once — a repeat would read
    as though order or weight meant something, and neither does."""
    names = [str(s).upper() for s in (raw if isinstance(raw, list) else [raw])]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(f"{where}.scheme names {name} twice — a code "
                             f"belongs to a scheme or it does not")
    return tuple(names)


EXPLAIN_CITED, EXPLAIN_STATED = "cited", "stated"


def _explain(where: str, spec: dict) -> str:
    """`explain:` as a strength — `cited`, `stated`, or "" for off. `true` is
    `cited`: asking for an explanation at all is asking that the prose
    mention the relation, and the stronger form is the one to spell out."""
    raw = spec.get("explain", False)
    if raw is True:
        return EXPLAIN_CITED
    if raw in (False, None, ""):
        return ""
    if raw in (EXPLAIN_CITED, EXPLAIN_STATED):
        return raw
    raise ValueError(
        f"{where}: `explain: {raw}` is not a strength — use `cited` (the body "
        f"cites each code) or `stated` (each citation also states the "
        f"relation); `true` means `cited`")


def _when(where: str, spec: dict, key: str) -> RequiredWhen | None:
    """`{ status = ["Proposed"] }` under `required_when` or `forbidden_when` —
    one field, one set of values. Validated eagerly, for the reason every
    other declaration is: a condition that can never hold, or one whose
    meaning the reader has to guess, surfaces as "no violations"."""
    raw = spec.get(key)
    if raw is None:
        return None
    if not isinstance(raw, dict) or not raw:
        raise ValueError(f"{where}: `{key}` is a table naming one field and "
                         f"the values that turn the rule on — "
                         f"`{{ status = [\"Proposed\"] }}`")
    if len(raw) > 1:
        raise ValueError(
            f"{where}: `{key}` names one field, not "
            f"{', '.join(sorted(raw))} — two conditions would need an `and` "
            f"or an `or` this config does not have")
    on, values = next(iter(raw.items()))
    values = tuple(str(v) for v in
                   (values if isinstance(values, list) else [values] if values
                    is not None else []))
    if not values:
        raise ValueError(f"{where}: `{key}.{on}` lists no values, so the "
                         f"condition can never hold")
    return RequiredWhen(on=str(on), values=values)


def _required_when(where: str, spec: dict, required: bool) -> RequiredWhen | None:
    when = _when(where, spec, "required_when")
    if when is not None and required:
        raise ValueError(f"{where}: the field is already always required, so "
                         f"`required_when` says nothing — drop one of them")
    return when


def _forbidden_when(where: str, spec: dict, required: bool,
                    required_when: RequiredWhen | None,
                    default=None) -> RequiredWhen | None:
    """The mirror of `_required_when` (ADR-125, #191), refusing the
    declarations that contradict themselves: a field always required and
    sometimes forbidden, one both required and forbidden on the same value,
    and one with a `default` — never absent, so the rule would fire on
    documents that never wrote the field."""
    when = _when(where, spec, "forbidden_when")
    if when is None:
        return None
    if required:
        raise ValueError(f"{where}: the field is always required, so "
                         f"`forbidden_when` would demand and forbid it at "
                         f"once — drop one of them")
    if (required_when is not None and required_when.on == when.on
            and (both := [v for v in when.values
                          if v in required_when.values])):
        raise ValueError(
            f"{where}: `{when.on}: {', '.join(both)}` makes the field both "
            f"required and forbidden — a value belongs in one of "
            f"`required_when` and `forbidden_when`, not both")
    if default is not None:
        raise ValueError(f"{where}: `forbidden_when` on a field with a "
                         f"`default` — the default is never absent, so every "
                         f"document in that state would be in breach "
                         f"without having written the field")
    return when


def _fields(prefix: str, raw: dict, scheme_dir: Path, root: Path,
            references: tuple, scaffolding: bool = False,
            vocabularies: dict | None = None,
            vocabulary_meta: dict | None = None) -> tuple:
    """Read a scheme's `schemes.X.fields` tables, as
    `(vocabularies, plain fields, derivations)`.

    One table for a field's shape and type. `vocabulary` is the one *type* it
    takes; `required_when` is a rule about when the field applies and needs no
    type, so a table declaring only that is a plain field — any truthy value,
    like a `requires` entry, demanded only under its condition (#170). A table
    declaring neither is an error rather than a field that constrains nothing,
    and a field also named in `references` is two declarations of one thing.

    `derive` says where the value comes from rather than what shape it is, so
    it is a declaration in its own right and composes with `vocabulary` — the
    pairing that gets "the first tag is a real topic" out of the vocabulary
    check already written, with no second check to keep in step (#216).

    Validated here, eagerly, for the reason tag groups are: a declared axis
    with no values, or a default no value matches, would surface as "no
    violations", which is the quiet failure a declaration exists to remove."""
    from .derive import parse as parse_derivation
    vocabularies = vocabularies or {}
    found = []
    plain: list[PlainField] = []
    rules = []
    groups: list[TagGroup] = []
    taken = {r.field for r in references}
    for field, spec in raw.items():
        where = f"luria.yaml: schemes.{prefix}.fields.{field}"
        _refuse_body(where, field)
        if field in taken:
            raise ValueError(f"{where}: `{field}` is also declared under "
                             f"`references`; a field has one declaration")
        if spec.get("from") is not None and spec.get("derive") is None:
            raise ValueError(
                f"{where}: `from` says which document to read and `derive` "
                f"says what to read off it — `from` alone renders nothing")
        rule = None
        if spec.get("derive") is not None:
            from .derive import parse_follow, whole_field
            follow = (parse_follow(f"{where}.from", spec["from"])
                      if spec.get("from") is not None else None)
            rule = parse_derivation(where, str(field), spec["derive"], follow)
            if spec.get("many") and not whole_field(rule.template):
                raise ValueError(
                    # `template`, not `spec`: this message quotes the literal
                    # `derive =` value, and `spec` also names the followed
                    # reference, which was written on its own line (#233).
                    f"{where}: `derive = \"{rule.template}\"` renders one value "
                    f"— an indexed field picks one element out of a list and a "
                    f"template with text around it builds a string, so the "
                    f"field holds one — drop `many`")
            if spec.get("required"):
                raise ValueError(
                    f"{where}: a derived field is present exactly when "
                    f"the fields it reads are, so `required` here would "
                    f"name the wrong line as the fix — require "
                    f"{', '.join(f'`{n}`' for n in rule.sources)} instead")
            if spec.get("default") is not None:
                raise ValueError(
                    f"{where}: `default` and `derive` are two answers to "
                    f"where the value comes from — keep one")
            rules.append(rule)
        name = spec.get("vocabulary")
        declares_groups = bool(spec.get("groups"))
        unique = bool(spec.get("unique", False))
        if unique and name:
            # A closed vocabulary exists to be shared: `topics` has thirteen
            # terms and hundreds of documents. Unique over it caps the scheme
            # at one document per term, which is never what a project means —
            # so this is a refusal rather than a check nobody would trip
            # (ADR-111, #165).
            raise ValueError(
                f"{where}: `unique` over a field drawn from vocabulary "
                f"{str(name)!r} would allow one document per term — a closed "
                f"vocabulary is shared by design; drop `vocabulary` if these "
                f"values are identifiers")
        if not name:
            required = bool(spec.get("required", False))
            many = bool(spec.get("many", False))
            when = _required_when(where, spec, required)
            forbid = _forbidden_when(where, spec, required, when)
            kind, default, low, high = _typed(where, spec, required, many)
            # `many` types a field too: it says the field holds a list, which
            # is what makes it nameable in a derivation or a chain and gives
            # the record page something to print. That is exactly what being
            # built in used to say about `tags` (ADR-098).
            if (when is None and forbid is None and not required
                    and rule is None and not kind
                    and not declares_groups and not many and not unique):
                raise ValueError(f"{where}: declares no type — `vocabulary = "
                                 f"\"NAME\"` types the field, `type = "
                                 f"\"integer\"` makes it a whole number, "
                                 f"`derive` says "
                                 f"where its value comes from, `many` says it "
                                 f"holds a list, `unique` says no two "
                                 f"documents share a value, `required_when` "
                                 f"says when it applies, `forbidden_when` "
                                 f"when it may not be written, `groups` says which "
                                 f"of its values combine, and a table with "
                                 f"none of them constrains nothing")
            plain.append(PlainField(field=str(field), required=required,
                                    many=many, required_when=when,
                                    forbidden_when=forbid, unique=unique,
                                    label=str(spec.get("label", "")).strip(),
                                    blurb=str(spec.get("blurb", "")).strip(),
                                    type=kind, default=default,
                                    min=low, max=high))
            # No vocabulary to derive membership from, so every group here
            # lists its own values — which `_tag_groups` already requires.
            groups.extend(_tag_groups(prefix, str(field),
                                      spec.get("groups", {}) or {}, {}))
            continue
        name = str(name)
        if name not in vocabularies and not scaffolding:
            raise ValueError(
                f"{where}: no vocabulary named {name!r} — a field's values are "
                f"declared once under `vocabularies:` and referenced by name, "
                f"so that two schemes can share one "
                f"(declared: {', '.join(sorted(vocabularies)) or 'none'})")
        values = dict(vocabularies.get(name) or {})
        meta = dict((vocabulary_meta or {}).get(name) or {})
        if not values and not scaffolding:
            # Absent is not the same as empty when a scaffold is being
            # planned: `luria init` reads the config to decide what to
            # write, and the vocabulary is one of the things it is about to
            # write. Every other caller keeps ADR-076's eager rule.
            raise ValueError(
                f"{where}: vocabulary {name!r} declares no values, so "
                f"the field constrains nothing")
        many = bool(spec.get("many", False))
        required = bool(spec.get("required", False))
        default = spec.get("default")
        defaults = None
        if default is not None:
            if required:
                raise ValueError(
                    f"{where}: a field with a default is never absent, so "
                    f"`required` says nothing — drop one of them")
            if many and not isinstance(default, list):
                raise ValueError(f"{where}: `many = true`, so `default` must "
                                 f"be a list")
            if not many and isinstance(default, list):
                raise ValueError(f"{where}: `default` must be one value, since "
                                 f"the field holds one (`many = true` for a "
                                 f"list)")
            defaults = tuple(str(v) for v in
                             (default if isinstance(default, list) else [default]))
            if bad := [d for d in defaults if d not in values]:
                raise ValueError(
                    f"{where}: default {', '.join(bad)} is not in vocabulary "
                    f"{name!r} (values: {', '.join(values)})")
        found.append(Vocabulary(field=str(field), name=name,
                                values_by_name=values,
                                source=str(meta.get("source") or ""),
                                many=many, required=required,
                                default=defaults,
                                closed=bool(spec.get("closed", True)),
                                # From the SET too (#281). The rule an alert
                                # explains — whether the list is closed
                                # because it is finished — is a fact about
                                # the vocabulary, and a record whose three
                                # schemes name one vocabulary would otherwise
                                # write the same sentence three times.
                                alert=meta.get("alert", ""),
                                # From the SET, not this field: a vocabulary
                                # two schemes share is described once, which
                                # is the whole reason it is declared centrally
                                # (#279).
                                label=meta.get("label", ""),
                                blurb=meta.get("blurb", ""),
                                required_when=(when := _required_when(
                                    where, spec, required)),
                                forbidden_when=_forbidden_when(
                                    where, spec, required, when,
                                    defaults)))
        # A group constrains a subset of THIS field's values, so it is read
        # here with the field rather than from a scheme-level table that
        # could only ever have meant `tags` (ADR-098).
        groups.extend(_tag_groups(prefix, str(field),
                                  spec.get("groups", {}) or {}, values))
    return tuple(found), tuple(plain), tuple(rules), tuple(groups)


def _fragment(spec) -> Fragment:
    if isinstance(spec, dict):
        return Fragment(Path(spec.get("file") or spec.get("target") or ""),
                        spec.get("style", "append"))
    return Fragment(Path(spec))


@dataclass(frozen=True)
class View:
    """A Jinja template rendered over the record into a file (ADR-130).

        views:
          bootloader:
            template: record/views.d/CLAUDE.md.j2
            output: CLAUDE.md

    `luria index` renders it with every other view, and `--check` reports it
    stale like any other. The template reads the record through `doc`,
    `docs`, `schemes` and `vocabulary`, writes codes bare, and composes with
    Jinja's own `include`, `import` and `extends`, resolved from the project
    root. The output passes through the link fixer in its own frame, so no
    template spells a link target. See `luria/views.py`."""
    name: str
    # The Jinja source, relative to the project root. Keep it out of every
    # directory the link fixer scans: a code inside an expression would be
    # rewritten into a link. Or `luria:NAME`, one of luria's own.
    template: Path | str
    # Where the rendered text lands: any path in the repository, a root file
    # such as `CLAUDE.md` included. A markdown output is stamped as generated.
    output: Path
    # Whether the output stops moving once endorsed (ADR-130). A pinned
    # view is rendered and its reads hashed by `luria views --pin NAME`,
    # into `views.lock.json`; after that `luria index` leaves the committed
    # output alone, and `luria lint` reports `view-drift` when what the view
    # read has changed since. For an output that is published: a submitted
    # paper, a released document.
    pin: bool = False
    # For a view luria supplies: the values its template reads, and the
    # config key that asked for it (`patterns.NAME`).
    context: dict = dcfield(default_factory=dict, compare=False, hash=False)
    origin: str = ""
    # A vocabulary to render the template once per term of: one output per
    # term, its file name spelling the term as `{term}`, the template reading
    # the term as `term` (`.value`, `.label`, `.blurb`). Each is a view of its
    # own, named `NAME/VALUE`, pinned and reported by that name. The
    # directory the pages land in is the generator's, so a page whose term
    # is gone is an orphan, as a retired tag's page is.
    #
    # Or `SCHEME.field`, a field the scheme's index groups by: one page per
    # value the index lists, the template reading the value's page context
    # (`luria:scheme-value.md.j2` documents it). A value page exists only
    # because a view like this renders it (ADR-147). The values are the
    # documents', so they are expanded when the record is read, not here:
    # the view stays one entry, its output keeping `{term}`.
    each: str = ""
    # The term one expanded view renders: set by the expansion, not written.
    _term: str = ""

    @property
    def where(self) -> str:
        return self.origin or f"views.{self.name}"

    @property
    def field(self) -> tuple[str, str] | None:
        """`(prefix, field)` for a view rendered per value of a scheme's
        grouped field; None for any other."""
        if "." not in self.each:
            return None
        prefix, field = self.each.split(".", 1)
        return prefix, field


@dataclass(frozen=True)
class DivergenceAck:
    """One field's entry under `lint.divergent_relations`: why its
    declarations differ, and, when scoped, which converses are meant.

    `converses` None excuses the field whatever it comes to say, the first
    form, kept for the configs written in it. A set names the readings the
    project means, None in it standing for "no converse", so a later copy
    that adds another is still reported."""
    why: str
    converses: frozenset[str | None] | None = None


def _extensions(raw: dict) -> dict[str, dict]:
    """`extensions:`, checked for shape only: each value is the extension's
    own settings, and only the extension knows what they mean.

    Also where the identifier check's old spellings are refused. They are
    not ignored, because a dial that silently does nothing would read as a
    check that ran clean (DP-001). The check moved out of core into
    `luria-sources` (ADR-164), and each message says where its
    setting went."""
    if "network" in (raw.get("lint") or {}):
        raise ValueError(
            "luria.yaml: `lint.network` moved to `extensions.sources.network` "
            "— the identifier check is the `luria-sources` extension now "
            "(`extensions/luria-sources` in luria's repository), and core "
            "lint never reaches the network (ADR-164)")
    for prefix, spec in (raw.get("remotes") or {}).items():
        if isinstance(spec, dict) and "title_re" in spec:
            raise ValueError(
                f"luria.yaml: `remotes.{prefix}.title_re` moved to "
                f"`extensions.sources.titles.{str(prefix).upper()}.pattern`, "
                f"beside the URL it reads (`url`, formerly `uris.title`) — the "
                "identifier check is the `luria-sources` extension now "
                "(`extensions/luria-sources` in luria's repository, "
                "ADR-164)")
    declared = raw.get("extensions") or {}
    if not isinstance(declared, dict):
        raise ValueError("luria.yaml: `extensions` maps an extension's name "
                         f"to its settings, not {declared!r}")
    out: dict[str, dict] = {}
    for name, settings in declared.items():
        settings = {} if settings is None else settings
        if not isinstance(settings, dict):
            raise ValueError(
                f"luria.yaml: `extensions.{name}` takes a mapping of that "
                f"extension's settings (`{{}}` for none), not {settings!r}")
        out[str(name)] = settings
    return out


def _divergent(raw) -> dict[str, DivergenceAck] | None:
    """`lint.divergent_relations` read: off, on, or on with acknowledgements.

    An acknowledgement carries its reason, as a directive does: a field
    excused in silence reads the same as one nobody looked at. It is either
    the reason alone, excusing the whole field, or a mapping with `why` and
    the `converses` it accepts."""
    if raw is None or raw is False:
        return None
    if raw is True:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(
            "lint.divergent_relations: give `true`, `false`, or a mapping of "
            f"field name to the reason its declarations differ, not {raw!r}")
    out: dict[str, DivergenceAck] = {}
    for field, spec in raw.items():
        where = f"lint.divergent_relations.{field}"
        if isinstance(spec, dict):
            unknown = set(spec) - {"why", "converses"}
            if unknown:
                raise ValueError(f"{where}: unknown key(s) {sorted(unknown)}; "
                                 "an acknowledgement takes `why` and "
                                 "`converses`")
            why, converses = spec.get("why"), spec.get("converses")
            if not isinstance(converses, list) or not converses:
                raise ValueError(
                    f"{where}.converses: list the converses the field may "
                    "name, `null` for none")
            accepted = frozenset(
                None if c is None else str(c) for c in converses)
        else:
            why, accepted = spec, None
        if not isinstance(why, str) or not why.strip():
            raise ValueError(f"{where}: an acknowledgement needs a reason "
                             "(`why`), as a directive does")
        out[str(field)] = DivergenceAck(why.strip(), accepted)
    return out


def _repair(raw: dict) -> dict[str, bool]:
    """The `repair:` table, every flag present and each one true or false.

    Refused rather than ignored, either way: a misspelt flag reads exactly
    like a flag left off (DP-15), and `"yes"` is not a value YAML or Fire
    agrees on."""
    known = DEFAULTS["repair"]
    if unknown := sorted(set(raw) - set(known)):
        raise ValueError(f"luria.yaml: repair: unknown key(s) "
                         f"{', '.join(unknown)} (the flags of `luria repair` "
                         f"are {', '.join(sorted(known))})")
    out = {**known, **raw}
    for key, value in out.items():
        if not isinstance(value, bool):
            raise ValueError(f"luria.yaml: repair.{key} is true or false, "
                             f"not {value!r}")
    return out


PLACEHOLDER = "{term}"


def _each(where: str, spec: dict, vocabularies: dict,
          schemes: dict | None = None) -> list[str] | None:
    """The terms a view renders once per, `[]` for a view of one output, or
    None for one rendered per value of a scheme's grouped field, whose
    values are only known once the documents are read.

    Every way of half-writing it is refused, because each renders something
    that looks like a page: `each` without the placeholder writes every term
    over one file, and the placeholder without `each` writes one file
    literally named `{term}` (DP-15)."""
    vocabulary = str(spec.get("each") or "").strip()
    output = str(spec["output"])
    if not vocabulary:
        if PLACEHOLDER in output:
            raise ValueError(f"{where}: `output` spells {PLACEHOLDER} but the "
                             "view names no vocabulary in `each` to fill it")
        return []
    if PLACEHOLDER not in Path(output).name:
        raise ValueError(
            f"{where}: `each` needs {PLACEHOLDER} in the output's file name"
            + (", not its directory, so the directory is the generator's"
               if PLACEHOLDER in output else
               ", or every term renders into the same file"))
    if "." in vocabulary:
        return _each_field(where, vocabulary, spec, schemes or {})
    if vocabulary not in vocabularies:
        raise ValueError(f"{where}: `each: {vocabulary}` names no vocabulary "
                         f"(vocabularies: "
                         f"{', '.join(sorted(vocabularies)) or 'none'})")
    terms = [str(t) for t in vocabularies[vocabulary]]
    for term in terms:
        if (not term or term.startswith(".") or "/" in term
                or "\\" in term):
            raise ValueError(f"{where}: the term `{term}` of `{vocabulary}` "
                             "is no file name, so it has no page to render")
    return terms


def _each_field(where: str, each: str, spec: dict, schemes: dict) -> None:
    """`each: SCHEME.field`, checked: an index-rendered scheme, a field
    its index groups by. A pinned one is refused: its pages come and go
    with the values, so there is no fixed set to endorse."""
    prefix, field = each.split(".", 1)
    scheme = schemes.get(prefix)
    if scheme is None or scheme.render != "index":
        raise ValueError(f"{where}: `each: {each}` names no scheme whose "
                         f"index groups by a field (schemes: "
                         f"{', '.join(sorted(p for p, s in schemes.items() if s.render == 'index')) or 'none'})")
    if field not in scheme.grouped_fields:
        raise ValueError(f"{where}: `each: {each}`: {prefix}'s index does not "
                         f"group by `{field}` (it groups by "
                         f"{', '.join(scheme.grouped_fields) or 'nothing'})")
    if spec.get("pin"):
        raise ValueError(f"{where}: a view per value of {each} cannot be "
                         "pinned: its pages come and go with the values")
    return None


def _views(raw: dict, root: Path,
           patterns: dict | None = None,
           vocabularies: dict | None = None,
           schemes: dict | None = None) -> dict[str, View]:
    """Every declared view. Both paths are required: a view without a
    template renders nothing, and a view without an output renders it
    nowhere — either looks exactly like a view that is current (DP-15)."""
    out: dict[str, View] = {}
    for name, spec in raw.items():
        spec = spec or {}
        where = f"luria.yaml: views.{name}"
        for key in ("template", "output"):
            if not str(spec.get(key) or "").strip():
                raise ValueError(f"{where}: no `{key}` — a view needs the "
                                 "template it renders and the file it "
                                 "renders into")
        if unknown := sorted(set(spec) - {"template", "output", "pin",
                                          "each"}):
            raise ValueError(f"{where}: unknown key(s) {', '.join(unknown)} "
                             "(a view takes `template`, `output`, `pin` and "
                             "`each`)")
        if not isinstance(spec.get("pin", False), bool):
            raise ValueError(f"{where}: `pin` is true or false")
        terms = _each(where, spec, vocabularies or {}, schemes)
        output = str(spec["output"])
        if terms is None:
            template = str(spec["template"])
            out[str(name)] = View(
                name=str(name),
                template=(template if template.startswith("luria:")
                          else root / template),
                output=root / output, each=str(spec["each"]).strip())
            continue
        for term in terms or [""]:
            view = View(name=f"{name}/{term}" if terms else str(name),
                        template=root / str(spec["template"]),
                        output=root / output.replace(PLACEHOLDER, term),
                        pin=bool(spec.get("pin", False)),
                        each=str(spec.get("each") or "").strip(),
                        _term=term)
            if view.template.resolve() == view.output.resolve():
                raise ValueError(f"{where}: `output` is the template itself, "
                                 "so the first render would overwrite its "
                                 "source")
            out[view.name] = view
    # A pattern's page is a view luria supplies (#373), one per output
    # however many patterns share it.
    for group in pages(patterns or {}).values():
        first = group[0]

        def chosen(key, default):
            return next((getattr(p, key) for p in group if key in p._set),
                        default)
        key = f"patterns.{first.name}"
        names = [f"patterns.{p.name}" for p in group]
        origin = (" and ".join(names) if len(names) < 3
                  else ", ".join(names[:-1]) + " and " + names[-1])
        out[key] = View(key, "luria:pattern.md.j2", first.output,
                        origin=origin, context={
                            "patterns": [
                                {"name": p.name, "source": p.match,
                                 "columns": p.parsed.named} for p in group],
                            "layout": first.layout,
                            "facet_by": chosen("facet_by", ("status",)),
                            "blurb": chosen("blurb", ""),
                            "title": chosen("title", "") or first.name.replace(
                                "_", " ").capitalize()})
    return out


# The hop a pattern writes for a prose citation (`-[:CITES]->`). Spelled
# in capitals, as Cypher spells a relationship type, so that it cannot be
# read as one of the reference fields a record declares, which are not.
CITES = "CITES"

_ROLE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


@dataclass(frozen=True)
class Role:
    """Files that play a part by where they live, named once (ADR-167).

        roles:
          working: [".claude/briefs/**/*.md", "record/views.d/*.j2"]

    A brief, a skill or a view template is not a document — no code, no
    frontmatter — and what it cites still matters: it is what a reader acts
    on. A role makes those files nodes a pattern can stand on, as
    `(w:working)-[:CITES]->(c:CLAIM)`, and adds them to the reference scan
    if the code globs miss them. A document a role's globs match is that
    document's node, with the role besides. Which files play which part is
    the record's to say; luria interprets no role name.

    The value is the list of globs, or a table with `paths:` and a
    `blurb:`. A role's name is a pattern label, so it is letters, digits
    and underscores, and is not also a scheme's prefix.

    `scanned: true` in place of `paths:` names every file the reference
    scan reads — the documents outside `code.historical` and templates,
    the code globs, and every other role's files — read from the scan
    itself, so it cannot drift from `docs`, `code` and `historical` the
    way a copy of their globs would (DP-003). It is what a declared
    `retired-citations` check reads over."""

    name: str
    paths: tuple[str, ...]
    blurb: str = ""
    scanned: bool = False


def _pending(raw, schemes: dict) -> str:
    """The `pending:` group's name, refused when no scheme declares it on
    `status`: a report selecting nothing reads as a record with every
    question decided (DP-015)."""
    name = str(raw or "").strip()
    if not name:
        return ""
    if not any(g.name == name and g.field == "status"
               for s in schemes.values() for g in s.tag_groups):
        have = sorted({g.name for s in schemes.values()
                       for g in s.tag_groups if g.field == "status"})
        raise ValueError(
            f"luria.yaml: pending: no scheme declares a group `{name}` on "
            f"`status`, so the pending report would select nothing — "
            f"declare it under `schemes.X.fields.status.groups` "
            f"(status groups declared: {', '.join(have) or 'none'})")
    return name


def _roles(raw: dict, schemes: dict) -> dict[str, Role]:
    out: dict[str, Role] = {}
    for name, spec in raw.items():
        name = str(name)
        where = f"luria.yaml: roles.{name}"
        if not _ROLE_NAME.match(name):
            raise ValueError(
                f"{where}: a role's name is a pattern label, so it is "
                f"letters, digits and underscores — `{name}` is not")
        if name in schemes:
            raise ValueError(
                f"{where}: `{name}` is also a scheme, so `({name})` in a "
                f"pattern would mean two things — rename the role")
        table = spec if isinstance(spec, dict) else {"paths": spec}
        if unknown := set(table) - {"paths", "blurb", "scanned"}:
            raise ValueError(
                f"{where}: {', '.join(sorted(unknown))} is not a key — a "
                f"role is its `paths:` or `scanned: true`, and an optional "
                f"`blurb:`")
        scanned = table.get("scanned", False)
        if not isinstance(scanned, bool):
            raise ValueError(f"{where}: `scanned` is true or false, not "
                             f"{scanned!r}")
        paths = table.get("paths") or ()
        paths = (paths,) if isinstance(paths, str) else tuple(
            str(g) for g in paths)
        if scanned and paths:
            raise ValueError(
                f"{where}: names `paths:` and `scanned: true` — a role is "
                f"either its globs or the files the reference scan reads")
        if not paths and not scanned:
            raise ValueError(f"{where}: names no paths, so it names no files")
        out[name] = Role(name=name, paths=paths, scanned=scanned,
                         blurb=str(table.get("blurb", "")).strip())
    return out


@dataclass(frozen=True)
class NamedPattern:
    """A named path pattern: a relation between documents that no single
    field holds, written in Cypher's pattern syntax (#371).

        patterns:
          follows_from: (b:CLAIM)<-[:concludes]-(i:INF)<-[:premise_of]-(a:CLAIM)

    A node's label is a scheme and an edge's type is a reference field
    declared on the node the arrow leaves; the hop holds exactly when the
    relation does, read from either side as a chain reads a field. The
    pattern above relates a claim to the claims it follows from, through the
    inference that concludes it — a step two fields state between them and
    neither states alone.

    A chain names a pattern in `relation` or `sibling` wherever it names a
    field. It reads like the field it stands in for: the first node is the
    step, the last node the one it builds on, so `follows_from` nests a
    conclusion under its premises. A named inner node (`i`) is shown as what
    the step went *through*; an anonymous one (`(:INF)`) is matched and not
    shown.

    The subset: one label per node, or several with `|` between them
    (`(r:CLAIM|LEAD)`, a node of either scheme), or a bare `(c)` naming a
    node bound earlier; directed typed hops with `|` between fields, variable length on
    one hop (`-[:extends*]->`, `*2..`, `*..3`), literal equality on a node's
    frontmatter (`{status: 'Active'}`), comparisons of a node's own fields
    inside it (`(p:CLAIM WHERE p.status <> 'Active')`, `... IN ['Proposed',
    'Open']`, `NOT ... IN [...]`) joined by `AND` and `OR`, with `AND`
    binding tighter and parentheses to group (`(r:LIT WHERE r.status IN
    retired AND NOT r.status IN citable)`), and `WHERE NOT` followed by a
    fixed path. A node whose comparisons, or one `OR` alternative of them,
    can match no document is refused at load. In place of a list, `IN` may
    name a group the node's scheme declares on that field (`p.status IN retired`): the group says what the
    words mean, so the pattern need not repeat them, and a group the
    scheme does not declare on that field is refused at load. A label may
    also be a role (`roles:`), which stands on the files it names, and
    `-[:CITES]->` is the hop from a document or a file to each document its
    text cites — the citations the reference scan reads. A file has no
    frontmatter and holds no field, so a role node takes no property or
    test, leaves only by `CITES`, and is never cited. An alternation reads
    as one pattern per label, every combination of them, each checked on
    its own: a hop, a property or a group is refused naming the one label
    that cannot take it, and a group named in a test resolves in each
    label's own scheme — `(r:CLAIM|LEAD WHERE r.status IN retired)` means
    whatever each declares `retired` to be. A label named twice, or more
    than 256 combinations, is refused. Inside a `WHERE NOT` a node may
    go unlabelled, `(s)` or `()`, and stands on any document: alternations
    multiply independently, so a successor exception written across
    schemes — `WHERE NOT (w)-[:CITES]->(s)<-[:superseded_by]-(r)` — leaves
    the successor's scheme to the field. Hops land on such a node but none
    leaves it, and it reads no field, since no scheme says what it holds.
    A document without the field
    matches no comparison, as Cypher's
    null; on a list field `IN` holds when any value is listed, and `<>` and
    `NOT ... IN` when none is. `MATCH`, `RETURN`, `OPTIONAL MATCH`, undirected and named edges,
    shortest paths and writes are refused at load, by name. Every label,
    hop and property is checked against the schemes then too — a pattern
    over a field nothing declares matches nothing, and nothing looks exactly
    like a record with nothing to say (DP-15).

    The value is the pattern itself, or a table with `match:` and a `blurb:`
    when the pattern wants a sentence of explanation.

    **A pattern as a finding.** `report: true` makes every match a row of a
    warning class named after the pattern, so a shape the record should not
    contain becomes configuration rather than a luria release:

        patterns:
          inverted_premise:
            match: "(c:CLAIM {status: 'Active'})-[:rests_on]->(p:CLAIM {status: 'Proposed'})"
            report: true
            blurb: An Active claim resting on a Proposed one.

    (Quoted, because a property map's `: ` is not allowed in a plain YAML
    scalar.)

    The class `inverted_premise` is then reported by `luria lint` and named
    in `lint.fail_on`, `lint.mute` and `lint.baseline` like any built-in
    one. A row names the match's first node's document, and that document
    acknowledges its rows with `pattern-ok: inverted_premise — reason`
    (any scope; one that answers for no row is reported stale). Codes after
    the name narrow it to the matches holding one of them,
    `pattern-ok: inverted_premise CLAIM-001 — reason`, and a code in no
    match is reported stale too. A pattern
    named like a built-in class is refused at load: one name, one class.

    `acknowledgement: dated` makes a shape tolerable for a while and never
    for good: only a `pattern-ok` carrying `until <date>` answers for its
    matches, and an undated one is reported stale saying so. The default,
    `any`, takes either. Whether a finding may be waved through for good is
    a property of the check, so it is declared beside it (ADR-167).

    **A pattern as a page.** `output: docs/unopposed.md` (and an optional
    `title:`) renders every match there, acknowledged or not. It is a view
    luria supplies (ADR-130), a list and never a finding; a pattern may have
    a page, a class, or both.

    The page is an outline. A match is the path of its named nodes in
    pattern order, and matches merge where they share a prefix: each node
    renders once under its parent as a chain step does,
    `- [CODE](link) — title *(facets)*`, siblings and roots in code order.
    `facet_by` names what a step shows beside its title, `[status]` unless
    set; each facet is a field some scheme of the named nodes can hold, and
    a node whose scheme cannot hold one omits it. `layout: table` gives one
    row per match and one column per named node instead, for pairs that
    nesting would not help.

    **Patterns may share a page.** Several naming one `output` render one
    outline of all their matches, merged by position — the n-th named node
    of each is the n-th column, whatever its variable is called — so a
    pattern that is a prefix of a longer one lists what the longer one
    misses:

        patterns:
          bare: (c:CLAIM)<-[:concludes]-(g:ARG)
          undercut: (c:CLAIM)<-[:concludes]-(g:ARG)<-[:undercuts]-(u:CLAIM)

    With `output: docs/dialectic.md` on both, every argument sits under its
    conclusion, undercut or not, and each undercutter under the argument.
    Tables sharing a page are listed one after another, each with its own
    columns. They share one `layout`; `title`, `blurb` and `facet_by` are
    set on any one of them (or the same on several), and the page is titled
    after the first pattern when none sets one. An outline is as deep as
    its longest pattern: a reply to a reply to a reply, unbounded, is a
    transitive walk, which is a chain's."""
    name: str
    match: str
    blurb: str = ""
    report: bool = False
    # `acknowledgement: dated`: only a `pattern-ok` with `until <date>`
    # answers for a match.
    dated: bool = False
    output: Path | None = None
    title: str = ""
    # How the page arranges its matches: `outline` nests them by shared
    # prefix, `table` lists one row per match.
    layout: str = "outline"
    # What each step of an outline shows beside its title, as on a chain.
    facet_by: tuple[str, ...] = ("status",)
    # The keys the table set, so a page several patterns share can tell a
    # value one of them chose from a default.
    _set: frozenset = dcfield(default=frozenset(), compare=False, repr=False)
    # The parse, done once at load so a malformed pattern is a config error
    # rather than a page that fails to render.
    _parsed: object = dcfield(default=None, compare=False, repr=False)

    @property
    def parsed(self):
        return self._parsed


@dataclass(frozen=True)
class Chain:
    """A relation walked transitively and rendered as sequences (#171).

        chains:
          lineage:
            scheme: LIT
            relation: extends
            sibling: compared_against
            output: docs/lineage.md
            title: Lines of work
    `relation` takes one field or several — `["extends", "corrects"]` — and
    several are walked as one spine (#211). That is not a convenience: a
    record can carry succession with a sign, where "builds on the parent" and
    "exists because the parent is broken" are both steps in one line and one
    relation renders them identically. Two relations state the difference
    where a per-entry attribute would have to qualify a reference, which is
    the shape the consumer record's own ADR-011 refuses. The sign is which
    field the code sits in.

    `edges.py` already reads a reference field as a typed relation, and the
    site already renders each page's neighbours. What no view answered is
    *what sequence is this document a step in* — and that is the question the
    documents themselves were answering, one prose paragraph each, until two
    of them went stale on the same fact and had to be corrected in two
    places.

    Both fields must be declared references on the scheme; a chain over a
    field nothing declares would render nothing, and nothing looks exactly
    like current (DP-15)."""
    name: str
    scheme: str
    # The spine, always a tuple — one relation is the common case and reads
    # as `relation = "extends"`, which is why the key stays singular: it
    # names the concept, not the count. `facet_by` takes either shape too.
    relation: tuple[str, ...]
    # Where luria writes the chain's page, or None when it writes none and a
    # publication binding says where mantle does (ADR-171).
    output: Path | None
    sibling: str = ""
    title: str = ""
    # A second field to show beside each step's status (#173). A record can
    # carry an axis the status cannot express — how far the *field* has
    # converged, as against what the record itself asserts — and without this
    # the page renders an agreed trunk and a disputed branch identically,
    # which is the one distinction a line of work exists to show.
    #
    # The facets a step is classified along, in render order — `status`
    # included, and named rather than assumed.
    #
    # Named for what the fields ARE rather than for what the renderer does
    # with them. They are independent axes of one document — ADR-076 calls
    # `status` and `tags` exactly that, and already writes a page per
    # vocabulary value, which is faceted browsing. A chain shows one
    # document's values along each.
    #
    # It was `annotate` first, meaning "the OTHER field" beside a hardcoded
    # status: a verb whose object was the thing it sat next to. When the
    # list became the whole content there was nothing left to annotate, and
    # the word outlived what it described.
    facet_by: tuple[str, ...] = ("status",)
    # The other half of the pair (#279). `title` was already here; a chain
    # is a rendered page like a journal, so it takes `blurb` too.
    blurb: str = ""
    # The field a step in this chain asserts it shares with its neighbours
    # (#214) — both with the neighbour directly, and with every other member
    # of the line it lands in, which is the part only a chain can assert.
    #
    # Unset asserts nothing, and that is the default because a relation with
    # no shared field is the ordinary case rather than the careless one: what
    # two documents have in common is often the thing the relation itself
    # names, and no other field repeats it. A check with no such field to read
    # would report every line, and a report that fires on everything ranks
    # nothing (DP-15).
    #
    # The edge half of this is also declarable on the relation, where it
    # applies whether or not a chain walks the field, and where it may cross
    # schemes — see `Reference.invariant` (#272).
    invariant: str = ""


@dataclass(frozen=True)
class Journal:
    """Dated entries that persist, rendered into books (ADR-020).

        journals:
          devlog:
            dir: record/devlog.d      # entries, partitioned yyyy/mm/dd/
            output: docs/devlog       # a directory of books plus an index
            granularity: month        # year | month | day
            title: Development log
            blurb: "…"                # optional prose for the index

    The difference from a fragment directory is that nothing is consumed: an
    entry was true when written and stays true, so the view is *generated* from
    sources that persist rather than collected from sources that are deleted."""
    name: str
    dir: Path
    output: Path
    granularity: str = "month"
    title: str = "Journal"
    blurb: str = ""
    _root: Path = Path(".")

    @property
    def rel_dir(self) -> str:
        try:
            return str(self.dir.relative_to(self._root))
        except ValueError:
            return self.dir.name


@dataclass(frozen=True)
class Site:
    """How the record publishes as a browsable site (ADR-042).

        site:
          title: Luria
          base_url: dmarx.github.io/luria
          source_url: https://github.com/dmarx/luria/blob/HEAD
          exclude:
          - template/**

    Only `exclude` is genuinely per-project: the rest default off `issue_url`,
    because a project that told Luria where its issues live has already told
    it which GitHub repository it is (DP-3 — derive the projection).

    `source_url` is where a link lands when its target is a repository file
    the site does not publish: a workflow, a template, the licence. Empty
    means "leave those links alone", and `luria site` says how many it left.

    The branding keys are the project's own artwork, cited by path:

        site:
          icon: assets/brand/icon.svg     # favicon, any square image
          logo: assets/brand/lockup.svg   # shown in place of the title
          logo_dark: assets/brand/lockup-inverted.svg   # optional

        site:
          theme:
            light:
              light: "#f4f1e8"          # any of Quartz's colour names

    `logo_dark` is only needed when the artwork can't invert itself. A logo
    whose SVG exposes a `--luria-ink` custom property — the convention this
    project's own kit uses — is re-inked to the theme automatically, and one
    that doesn't is used as it is in both modes."""
    title: str
    base_url: str
    source_url: str
    exclude: tuple[str, ...] = ()
    # Whether this record is published. `base_url` derives for every GitHub
    # project whether or not anyone deploys, so it cannot answer the question
    # on its own; this can, and it defaults to the conventional case.
    publish: bool = True
    icon: Path | None = None
    logo: Path | None = None
    logo_dark: Path | None = None
    theme: dict = dcfield(default_factory=dict)
    # How a page is titled, as a template over `{code}` and `{title}`
    # (#405). The default keeps the code, so a graph node or search card can
    # be matched to the code a reader followed; `"{title}"` titles a page by
    # its title alone, which a record that labels by title may prefer.
    page_title: str = "{code}: {title}"
    # Whether Quartz renders a social-card image for every page. The first
    # timed build of luria's own site (Pages run 368, 2026-11-27) found it
    # was most of the build: page HTML was done at 18.5 s, the card emitter
    # ran to 73.5 s, making 540 images, 8.66 MB of a 28.54 MB site. Off, Quartz
    # points every page's preview at one site-wide image instead.
    social_cards: bool = True


@dataclass(frozen=True)
class Config:
    root: Path
    # Every named vocabulary, defined once and referenced by name. Was a
    # `tags.yaml`/`statuses.yaml` beside each scheme's records, which meant a
    # vocabulary two schemes share had to be two files — and in the corpus
    # that motivated this, ten of thirteen entries had silently drifted apart
    # (ADR-098).
    vocabularies: dict[str, dict]
    # What each vocabulary IS, keyed by name (#279) — `{label, blurb}`, empty
    # for one written in the flat form. Kept beside `vocabularies` rather than
    # inside it so every consumer of the values map reads exactly what it
    # read before.
    vocabulary_meta: dict[str, dict]
    issue_url: str
    docs: Path
    decisions: Path
    design_principles: Path
    reports: Path
    fragments: dict[str, Fragment]      # fragment dir name → how it assembles
    code_globs: tuple[str, ...]
    historical: frozenset[Path]
    schemes: dict[str, Scheme]
    remotes: dict[str, Remote]
    journals: dict[str, Journal]
    chains: dict[str, Chain]
    views: dict[str, "View"]
    patterns: dict[str, NamedPattern]
    roles: dict[str, Role]
    stale_days: int
    # The status group the pending report selects (`pending:`); "" for the
    # built-in `Proposed` and `Deferred`, until the upgrade step declares it.
    pending: str
    user_agent: str                     # what every request announces
    fail_on: tuple[str, ...]            # warning classes promoted to failures
    # Per-class standing counts (#307). A class at or below its number reports
    # as usual; above it, the excess is a violation naming both figures. Below
    # it, the run says so — a baseline nobody lowers is a ratchet pointing the
    # wrong way, and the report is the only place that will ever notice.
    baseline: dict[str, int]
    # Warning classes a project has decided it does not want to see at all.
    # `fail_on` changes a class's CONSEQUENCE; this removes it from the
    # report. The two are deliberately separate dials, and naming a class in
    # both is a configuration error rather than a precedence question — a
    # project cannot both enforce a check and refuse to hear it.
    #
    # Muting is a blunter instrument than the acknowledgement directives and
    # is meant to be: those carry a reason at the site, which is right when
    # the finding is about a document. A check whose findings a project has
    # decided are not useful to it has nowhere to put such a reason, and the
    # alternative to a mute is people learning to skim past a line forever,
    # which costs the whole report its credibility (DP-1).
    mute: tuple[str, ...]               # warning classes suppressed entirely
    narrow_terms: tuple[str, ...]       # this project's nouns (narrow-titles)
    # Components this record opts into, name → their own settings, which
    # core passes through unread (`luria/extensions.py`).
    extensions: dict[str, dict]
    # `divergent-relations` (#423): None is off; a mapping is on, naming the
    # fields whose differing declarations the project means, each with why.
    # `luria repair`'s flags as this record sets them (`repair:`): flag name →
    # value, every flag present. The command line overrides one for one run.
    repair: dict[str, bool]
    # Whole records nested inside this one — directory globs, each match
    # holding its own `luria.yaml` (ADR-077, relocated by ADR-078).
    #
    # This lived under `site` for as long as publishing was the only
    # thing that needed it. It isn't a site fact: it says this project contains
    # other projects, which is what `luria index` needs in order to regenerate
    # their views and what `--check` needs in order to notice a stale one. A
    # key that `index` has to reach into the site table to read is DP-16's
    # awkwardness — a distinction the layout had stopped expressing.
    include_records: tuple[str, ...] = ()
    # The reference fields that carry dependence, and the dependents at which
    # an undecided document is `load-bearing` (`reliance.py`).
    reliance: tuple[str, ...] = ()
    load_bearing: int | None = None
    # `divergent-relations` (#423): None is off; a mapping is on, naming the
    # fields whose differing declarations the project means, each with why.
    divergent_relations: dict[str, DivergenceAck] | None = None
    site: Site = None  # type: ignore[assignment]
    # A digest of the config text this was loaded from: what the per-file
    # fact cache keys on, so a fact read under one config is never served
    # under another (ADR-162). The text, not the file, because a
    # migration loads a stand-in that is not on disk.
    source_digest: str = ""
    # The files mantle's publication binds (views.yaml `files:`, ADR-171):
    # each file's (or directory's) path to its binding, and a value-page binding's pages by
    # the field they enumerate. luria writes, checks and sweeps none of
    # them, and links a value to its page where mantle writes one.
    published: dict[Path, str] = dcfield(default_factory=dict)
    published_values: dict[tuple[str, str], Path] = dcfield(default_factory=dict)
    _raw: dict = dcfield(default_factory=dict, repr=False)

    def nested_records(self) -> list[Path]:
        """Directories matched by `include_records` that are really records.

        One authoritative answer, because three callers need it and they must
        agree: `luria index` regenerates these, `luria index --check` compares
        them, and `luria site` mounts them. Two implementations of "which
        directories are nested records" would drift into a state where a record
        is published but never regenerated (DP-4).

        A match without a `luria.yaml` is skipped rather than failed —
        `examples/*` is the natural way to write "every example", and a stray
        directory beside them should not break a build. A *pattern* matching
        nothing is an error, raised by the callers, because an include that
        silently covers no record is a section of the project quietly not
        maintained (DP-1, DP-15)."""
        out = []
        for pattern in self.include_records:
            for path in sorted(self.root.glob(pattern)):
                if path.is_dir() and (path / CONFIG_NAME).exists():
                    out.append(path)
        return out

    def publishes(self, path: Path) -> bool:
        """Whether mantle's publication writes `path`: a file it binds, or
        one under a directory it binds (a journal's books), which it owns
        whole and sweeps itself (ADR-171)."""
        return path in self.published or any(d in self.published for d in path.parents)

    def value_view(self, prefix: str, field: str) -> "View | None":
        """The view that renders a page per value of this scheme's field,
        if one does: a value page exists only because a view renders it
        (ADR-147)."""
        return next((v for v in self.views.values()
                     if v.field == (prefix, field)), None)

    def value_page(self, prefix: str, field: str, value: str) -> Path | None:
        """Where a value's page renders, or None when neither a view nor
        mantle's publication writes the field's values — so nothing links to
        a page that is not there."""
        view = self.value_view(prefix, field)
        pattern = (view.output if view is not None
                   else self.published_values.get((prefix, field)))
        return (None if pattern is None else
                pattern.with_name(pattern.name.replace(PLACEHOLDER, str(value))))

    def unmatched_record_patterns(self) -> list[str]:
        """Patterns in `include_records` that name no record at all."""
        import fnmatch
        found = {p.relative_to(self.root).as_posix() for p in self.nested_records()}
        return [pat for pat in self.include_records
                if not any(fnmatch.fnmatch(rel, pat) for rel in found)]

    def _index_scheme(self):
        return next((s for s in self.schemes.values() if s.render == "index"),
                    None)

    @property
    def index(self) -> Path:
        s = self._index_scheme()
        return s.index_path if s else self.decisions / "README.md"

    @property
    def stub(self) -> Path:
        s = self._index_scheme()
        return s.stub if s else self.decisions / "README.stub"

    @property
    def tags(self) -> dict[str, dict]:
        """The index scheme's tag vocabulary."""
        s = self._index_scheme()
        return s.tags if s else {}

    @property
    def tag_dir(self) -> Path:
        s = self._index_scheme()
        return s.tag_dir if s else self.decisions / "tags"

    @property
    def config_doc(self) -> Path:
        """Where the generated configuration reference lands."""
        return self.docs / "configuration.md"

    @property
    def record_doc(self) -> Path:
        """Where the generated description of *this* project's record lands.

        Distinct from `config_doc` because they answer different questions and
        only one of them is about this repository: the reference is the schema
        (identical wherever Luria is installed), this page is the shape a
        particular project gave it."""
        return self.docs / "record.md"

    @property
    def owns_schema(self) -> bool:
        """True in the tree that *contains* the dataclasses the configuration
        reference is a projection of.

        The reference is generated rather than written so it cannot drift from
        `config.py` — an argument that only holds where `config.py` is a file
        the reader can open. Rendered into an adopting project it is a
        vendored copy of somebody else's schema, carrying a stamp that tells
        the reader to go edit a file they do not have, and going stale on
        their next upgrade with nothing in their repository responsible for
        it. So the page renders where its source lives, which is here (and in
        a project that vendored the package rather than installing it — for
        which the same argument holds, and the same file is present)."""
        return (self.root / "luria" / "config.py").resolve() \
            == Path(__file__).resolve()

    @property
    def remotes_lock(self) -> Path:
        """Discovered code→filename maps for the remotes, checked in.

        A lockfile rather than a live lookup: CI and an offline checkout have
        to resolve a foreign reference the same way a laptop with network does,
        and a private remote can only be read from a local clone anyway."""
        return self.root / "remotes.lock.json"

    def is_generated(self, path: Path) -> bool:
        """A view the generator owns. Rewriting one is pointless — the next
        build undoes it — so the reference fixer skips them."""
        files, dirs = self._generated
        return path in files or path.parent in dirs

    @cached_property
    def _generated(self) -> tuple[frozenset[Path], frozenset[Path]]:
        """What `is_generated` matches, as (files, parent directories) —
        derived from the config once, because the scanners ask about every
        file in the record and each ask used to compare the path against
        every view and every vocabulary directory in turn.

        The status reports count too (#35): they *list* retired and dangling
        codes, so scanning them would report the report — every flagged code
        would gain a citation site inside the page that flags it, and the
        view could never converge."""
        files: set[Path] = set()
        dirs: set[Path] = {self.reports}
        # The configuration reference (`luria index` renders it from this
        # module's own dataclasses). Generated for the usual reason — a
        # hand-written copy of a schema drifts — and flagged here for a second
        # one: the page is *made* of example codes, and `doc_refs.doc_files`
        # filters on this method, so the bare-reference lint and the fixer
        # both leave it alone.
        files.add(self.config_doc)
        # The record description, generated from this config for the same two
        # reasons: a hand-written "how our record works" drifts, and the page
        # is made of example codes.
        files.add(self.record_doc)
        # A chain page (#171). Generated for the usual reason, and excluded
        # here for a sharper one: its whole job is to show a line *including*
        # its retired steps, so scanning it would report every superseded
        # document in every chain as an unacknowledged citation — at a site
        # the reader must not edit, in a file the next build overwrites.
        files.update(c.output for c in self.chains.values())
        # A view's output (ADR-130), for the chain page's reason: a
        # code in it was put there by a template, so a finding sited in the
        # output names a line nobody can annotate. What a view reads is
        # checked at the template line instead (`view_reads`).
        # A view rendered per term or per value owns its pages' directory,
        # as `adr_index.view_dirs` and the lint's exemptions already say.
        files.update(v.output for v in self.views.values() if not v.each)
        dirs.update(v.output.parent for v in self.views.values() if v.each)
        for s in self.schemes.values():
            # The index, and a page per value of every field it groups by —
            # the axis's among them, on the same template and in the same
            # kind of directory (ADR-098).
            #
            # The non-axis half of this was missing for as long as
            # vocabularies existed, and invisible until a *retired* document
            # became a vocabulary member: the reference report scans what
            # this method does not exclude, so it found a citation of a
            # superseded document inside a page nobody can annotate — an
            # `inactive-ok:` written there is erased by the next build.
            # Worse, the page is written in the same pass that renders the
            # report, so the report saw the *previous* run's copy and
            # `luria index` stopped converging.
            if s.render == "index":
                files.add(s.index_path)
                dirs.update(s.vocab_dir(f) for f in s.grouped_fields)
            files.add(s.output)
        dirs.update(j.output for j in self.journals.values())
        # What mantle's publication writes is generated as much as what
        # luria wrote in its place (ADR-175): a chain page lists every
        # retired step of its line, and a value page names retired values.
        # A binding whose output is no file (a journal's books) is a directory.
        files.update(p for p in self.published if p.suffix == ".md")
        dirs.update(p for p in self.published if p.suffix != ".md")
        dirs.update(p.parent for p in self.published_values.values())
        # An unset output is None, which no path equals.
        return frozenset(files - {None}), frozenset(dirs - {None})

    def is_template(self, path: Path) -> bool:
        """A scheme's `_template.md` — a form, not a document.

        Luria reads it to scaffold new entries, so its example codes are
        illustrative by definition: a placeholder resolves to nothing, and a
        realistic example is a real document that may not be in force. Both
        were reported against the template itself on the record that
        motivated this, which is a finding about a form nobody filed
        (ADR-061).

        Exempt from the CODE machinery only. A template's relative link
        targets are still checked, because a broken path there is copied into
        every document made from it."""
        return path.name == "_template.md" and any(
            path.parent == scheme.dir for scheme in self.schemes.values())

    def is_historical(self, path: Path) -> bool:
        """A dated record: true about the day it was written, and never
        updated to stay true. Scanning one for stale references produces
        permanent, unactionable rows, so the status report skips it.

        Three shapes qualify: a file listed in `code.historical`, an
        uncollected fragment (it is about to *become* one), and anything in a
        journal — its entries and the books they render into alike. The last
        one is why this is a method rather than the set-membership test it used
        to be: a journal's entries are nested, so `path.parent` is not the
        journal directory."""
        if path in self.historical:
            return True
        fragment_dirs, journal_dirs = self._historical_dirs
        if path.parent in fragment_dirs:
            return True
        return not journal_dirs.isdisjoint(path.parents)

    @cached_property
    def _historical_dirs(self) -> tuple[frozenset[Path], frozenset[Path]]:
        """(fragment directories, journal directories) for `is_historical`,
        derived once: it is asked about every scanned file on every scan."""
        journals = self.journals.values()
        return (frozenset(self.root / d for d in self.fragments),
                frozenset([*(j.dir for j in journals),
                           *(j.output for j in journals)]))

    def link_base(self, path: Path) -> Path:
        """The directory a link written in `path` resolves against.

        Not always `path.parent`. A fragment is *assembled into* a file that
        lives somewhere else, so a link relative to the fragment's own directory
        breaks the moment it is collected (ADR-005). Two kinds of fragment
        qualify — a changelog/devlog fragment, and a document-rendered scheme's
        source, which is the same relationship wearing a different name.

        Remembered per path: it is a function of the config and the path
        alone, and linking one view's output asks it once per code on the
        page, 116,000 times on nucleation's views, where walking
        `path.parents` for each journal was a fifth of rendering them."""
        memo = self._link_base_memo
        if (hit := memo.get(path)) is None:
            hit = memo[path] = self._link_base(path)
        return hit

    @cached_property
    def _link_base_memo(self) -> dict[Path, Path]:
        return {}

    def _link_base(self, path: Path) -> Path:
        fragments, sources, stubs = self._link_bases
        if (base := fragments.get(path.parent)) is not None:
            return base
        # The first scheme in declaration order wins, as a walk would find it.
        hits = [hit for hit in (sources.get(path.parent), stubs.get(path))
                if hit is not None]
        if hits:
            return min(hits)[1]
        for journal in self.journals.values():
            if journal.dir in path.parents:
                return journal.output
        return path.parent

    @cached_property
    def _link_bases(self) -> tuple[dict[Path, Path],
                                   dict[Path, tuple[int, Path]],
                                   dict[Path, tuple[int, Path]]]:
        """`link_base`'s rules, indexed once rather than walked per call:
        fragment directory → base, and a document-rendered scheme's source
        directory or an index scheme's stub → (the scheme's position, base).
        The first rule to match wins, so a key keeps its first entry."""
        fragments: dict[Path, Path] = {}
        for name, fragment in self.fragments.items():
            fragments.setdefault(self.root / name,
                                 (self.root / fragment.target).parent)
        sources: dict[Path, tuple[int, Path]] = {}
        stubs: dict[Path, tuple[int, Path]] = {}
        for i, scheme in enumerate(self.schemes.values()):
            if scheme.render == "document" and scheme.output:
                sources.setdefault(scheme.dir, (i, scheme.output.parent))
            # An index scheme's stub is authored beside the sources but IS the
            # view's prose, so its links resolve from where the index renders.
            # The documents themselves resolve from where they sit — they are
            # read in place, arrived at by link (ADR-021).
            if scheme.render == "index":
                stubs.setdefault(scheme.stub, (i, scheme.view))
        return fragments, sources, stubs

    def rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.root))
        except ValueError:
            return str(path)

    def role_files(self) -> dict[str, list[Path]]:
        """Each role's files, as its globs find them now, sorted. Read from
        the tree at each call: a role names paths, not a fixed list."""
        out = self.globbed_role_files()
        if any(role.scanned for role in self.roles.values()):
            from . import ref_status
            every = ref_status.scanned_files()
            out.update({name: list(every) for name, role in self.roles.items()
                        if role.scanned})
        return {name: out[name] for name in self.roles}

    def globbed_role_files(self) -> dict[str, list[Path]]:
        """`role_files` for the roles that name globs: what the scan adds
        to its own set, which a `scanned: true` role is read from."""
        out: dict[str, list[Path]] = {}
        for name, role in self.roles.items():
            if role.scanned:
                continue
            found = {p for g in role.paths for p in self.root.glob(g)
                     if p.is_file()}
            out[name] = sorted(found)
        return out


# The tables whose entries a project names, as opposed to the settings tables
# whose keys Luria names. The distinction decides the merge rule (ADR-047).
FAMILIES = ("schemes", "fragments", "journals", "remotes", "chains",
            "patterns", "roles", "views")


class ConfigError(ValueError):
    """A `luria.yaml` luria refuses to load. Its message says what to write
    instead; the command line prints it without a traceback (`cli.main`),
    because a refusal is an instruction, not a crash. Still a `ValueError`,
    so every caller that caught a refusal before catches it now."""


# Where a refusal sends a reader for a how-to: the record's own tree does
# not hold luria's docs, so a relative path would name nothing there.
DOCS_URL = "https://github.com/dmarx/luria/blob/main/docs/"


def load(root: Path | None = None, text: str | None = None,
         scaffolding: bool = False) -> Config:
    """The config at `root`, or parsed from `text` when given.

    `text` exists for `luria init --config`: the scaffold has to be planned
    from a config that is not on disk yet (and, under `--dry-run`, never will
    be), so the parser is reachable without a write.

    A refusal — any `ValueError` whose message names `luria.yaml`, which is
    how every check here words one — is raised as a `ConfigError`. Any
    other exception is a defect and keeps its traceback."""
    try:
        return _load(root, text, scaffolding)
    except ConfigError:
        raise
    except yaml.YAMLError as why:
        raise ConfigError(f"luria.yaml: not valid YAML — {why}") from None
    except ValueError as why:
        if str(why).startswith("luria.yaml"):
            raise ConfigError(str(why)) from why
        raise


def _load(root: Path | None, text: str | None,
          scaffolding: bool) -> Config:
    root = root or find_root()
    raw = DEFAULTS
    parsed: dict = {}
    config_file = root / CONFIG_NAME
    if text is None:
        text = _STAND_IN.get(Path(root).resolve())
    if text is None and config_file.exists():
        text = config_file.read_text(encoding="utf-8")
    if text is not None:
        parsed = yaml.safe_load(text) or {}
        parsed = parsed.get("luria", parsed)
        raw = _merge(DEFAULTS, parsed)
        # A declared family replaces the default one rather than merging into
        # it (ADR-047): its entries are named by the project, and "you get the
        # ones you wrote" is the only reading under which a family can shrink.
        for family in FAMILIES:
            if family in parsed:
                raw[family] = parsed[family]

    # A key that asks luria for a page it no longer writes is refused before
    # anything reads it, with the binding that writes the page now (ADR-171).
    from . import rendering_keys
    if found := rendering_keys.moves(parsed):
        raise ValueError(rendering_keys.refusal(found, DOCS_URL))

    # The relation registry and shared fields become per-scheme tables
    # here, before anything reads a scheme (#423).
    from .registry import expand as expand_registry
    raw = expand_registry(raw)

    paths = raw["paths"]
    # A sourced vocabulary's terms are its scheme's documents, read in here
    # so everything after reads one table (`vocabulary_source.py`).
    from .vocabulary_source import resolve as resolve_sources
    vocabularies, vocabulary_meta = _vocabulary_tables(resolve_sources(
        raw.get("vocabularies") or {}, raw.get("schemes") or {}, root))
    cfg = Config(
        root=root,
        vocabularies=vocabularies,
        vocabulary_meta=vocabulary_meta,
        issue_url=raw.get("issue_url", ""),
        docs=root / paths["docs"],
        decisions=root / paths["decisions"],
        design_principles=root / paths["design_principles"],
        reports=root / paths["reports"],
        fragments={k: _fragment(v) for k, v in raw["fragments"].items()},
        code_globs=tuple(raw["code"]["globs"]),
        historical=frozenset(root / p for p in raw["code"]["historical"]),
        schemes=(schemes := _schemes(raw["schemes"], root, scaffolding,
                                     vocabularies, vocabulary_meta,
                                     remotes=tuple(str(r).upper() for r in
                                                   raw.get("remotes") or {}))),
        remotes={
            prefix.upper(): Remote(
                prefix.upper(),
                repo=spec.get("repo", ""),
                issue_url=spec.get("issue_url", ""),
                ref=spec.get("ref", "main"),
                dir=spec.get("dir", "record/decisions.d"),
                name=spec.get("name", ""),
                url=spec.get("url", ""),
                delim=spec.get("delim", "-"),
                uid=spec.get("uid", ""),
                pin_url=spec.get("pin_url", ""),
                pin=bool(spec.get("pin", False)),
                uris=_fold_uris(spec, f"remotes.{prefix.upper()}"),
                schemes={
                    s.upper(): RemoteScheme(
                        s.upper(),
                        dir=sub.get("dir", ""),
                        document=sub.get("document", ""),
                        anchor=sub.get("anchor", ""),
                        url=sub.get("url", ""),
                        pin_url=sub.get("pin_url", ""),
                        pin=bool(sub.get("pin", False)),
                        uris=_fold_uris(
                            sub, f"remotes.{prefix.upper()}.schemes.{s.upper()}"),
                    )
                    for s, sub in spec.get("schemes", {}).items()
                },
            )
            for prefix, spec in raw.get("remotes", {}).items()
        },
        journals={
            name: Journal(
                name,
                dir=root / spec["dir"],
                output=root / spec["output"],
                granularity=spec.get("granularity", "month"),
                title=spec.get("title", name.title()),
                blurb=spec.get("blurb", ""),
                _root=root,
            )
            for name, spec in raw.get("journals", {}).items()
        },
        roles=(roles := _roles(raw.get("roles") or {}, schemes)),
        patterns=(patterns := _patterns(raw.get("patterns") or {},
                                        schemes, root, roles)),
        chains=_chains(raw.get("chains", {}), schemes, root, patterns),
        views=_views(raw.get("views") or {}, root, patterns,
                     vocabularies, schemes),
        stale_days=int(raw.get("stale_days", 90)),
        pending=_pending(raw.get("pending"), schemes),
        user_agent=str(raw.get("user_agent")
                       or DEFAULTS["user_agent"]),
        fail_on=tuple(raw["lint"]["fail_on"]),
        baseline={str(k): int(v) for k, v in raw["lint"]["baseline"].items()},
        mute=tuple(raw["lint"]["mute"]),
        narrow_terms=tuple(raw["lint"].get("narrow_terms", [])),
        extensions=_extensions(raw),
        divergent_relations=_divergent(raw["lint"].get("divergent_relations")),
        repair=_repair(raw.get("repair") or {}),
        include_records=tuple(raw.get("include_records", ())),
        reliance=(reliance := _reliance(raw.get("reliance") or [], schemes)),
        load_bearing=_load_bearing(raw.get("load_bearing"), reliance),
        site=_site(raw, root),
        source_digest=hashlib.blake2b((text or "").encode("utf-8"),
                                      digest_size=16).hexdigest(),
        **_publication(root),
        _raw=raw,
    )
    _check_rendered(cfg)
    return cfg


# mantle's publication, beside luria.yaml (mantle's own default path).
PUBLICATION = "views.yaml"


def _publication(root: Path) -> dict:
    """Which files mantle's publication writes, read from its `files:` only.

    luria does not interpret the publication: what a binding lays out is
    mantle's to say and to check. It reads where each file lands, so that
    `luria index` does not write a second copy of it, report mantle's copy
    stale, or sweep it out of a view directory as an orphan (ADR-171). The
    alternative, naming the same paths again in luria.yaml, is a
    hand-maintained projection of views.yaml (DP-003)."""
    path = root / PUBLICATION
    if not path.is_file():
        return {"published": {}, "published_values": {}}
    files = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("files") or {}
    if not isinstance(files, dict):
        raise ValueError(f"{PUBLICATION}: `files` is a mapping of binding names to files, "
                         f"not {type(files).__name__}")
    published: dict[Path, str] = {}
    values: dict[tuple[str, str], Path] = {}
    for name, spec in files.items():
        output = str((spec or {}).get("output") or "")
        if not output:
            continue
        each = str(spec.get("each") or "")
        if PLACEHOLDER in output and "." in each:
            prefix, field = each.split(".", 1)
            values[(prefix.upper(), field)] = root / output
        else:
            published[root / output] = str(name)
    return {"published": published, "published_values": values}


def nameable(scheme) -> set[str]:
    """Every field a scheme can hold, whatever table declares it.

    One set rather than four, because every consumer that has to say "this
    names a field the scheme does not declare" wants the same four tables:
    `requires`, `references`, `vocabularies` and the plain `fields`. Since
    ADR-098 `tags` arrives through `vocabularies` like any other; `status`
    stays nameable undeclared because it alone has a default vocabulary."""
    return ({v.field for v in scheme.vocabularies}
            | {f.field for f in scheme.plain_fields}
            | {r.field for r in scheme.references}
            | set(scheme.requires) | {"status"})


# What may answer for a reported pattern's match: any `pattern-ok`, or only
# one that expires.
ACKNOWLEDGEMENTS = ("any", "dated")


def _patterns(raw: dict, schemes: dict, root: Path | None = None,
              roles: dict | None = None) -> dict[str, NamedPattern]:
    """Every declared pattern, parsed and checked against the schemes.

    Parsing refuses what is outside the subset (`patterns.parse`); the
    checks against the schemes — labels, hops, properties — are
    `consistency.check_patterns`, beside the other cross-scheme refusals."""
    from .pattern_groups import resolve as resolve_groups
    from .patterns import parse
    root = root or Path(".")
    out: dict[str, NamedPattern] = {}
    for name, spec in raw.items():
        name = str(name)
        table = spec if isinstance(spec, dict) else {"match": spec}
        if unknown := set(table) - {"match", "blurb", "report", "output",
                                    "title", "layout", "facet_by",
                                    "acknowledgement"}:
            raise ValueError(
                f"luria.yaml: patterns.{name}: {', '.join(sorted(unknown))} "
                f"is not a key — a pattern is its `match:`, an optional "
                f"`blurb:`, `report:`, `acknowledgement:`, `output:`, "
                f"`title:`, `layout:` and `facet_by:`")
        report = table.get("report", False)
        if not isinstance(report, bool):
            raise ValueError(
                f"luria.yaml: patterns.{name}.report: {report!r} is not true "
                f"or false")
        if report:
            # A pattern-backed class shares the dials' namespace with the
            # built-in ones, so a name both could mean is refused rather
            # than resolved (DP-1).
            from .lint import BUILTIN_CLASSES
            if name in BUILTIN_CLASSES:
                raise ValueError(
                    f"luria.yaml: patterns.{name}: `report: true` would make "
                    f"a warning class named {name!r}, which is already a "
                    f"built-in class — rename the pattern")
        ack = table.get("acknowledgement", "any")
        if ack not in ACKNOWLEDGEMENTS:
            raise ValueError(
                f"luria.yaml: patterns.{name}: `acknowledgement` is {ack!r} — "
                f"it is `any` (the default) or `dated`, an acknowledgement "
                f"that must carry `until <date>`")
        if "acknowledgement" in table and not report:
            raise ValueError(
                f"luria.yaml: patterns.{name}: `acknowledgement` says what "
                f"answers for a finding, and the pattern has no "
                f"`report: true` to make its matches findings")
        source = str(table.get("match") or "")
        parsed = resolve_groups(parse(name, source), schemes,
                                f"luria.yaml: patterns.{name}: ")
        output = root / str(table["output"]) if table.get("output") else None
        title = str(table.get("title") or "").strip()
        where = f"luria.yaml: patterns.{name}: "
        if title and output is None:
            raise ValueError(where + "`title` names a page, and there is no "
                             "`output` for it to head")
        if output is not None and not parsed.named:
            raise ValueError(where + "names no node, so a page of its matches "
                             "would have no columns — name one, as in "
                             "`(c:CLAIM)`")
        layout = str(table.get("layout") or "outline")
        if "layout" in table and output is None:
            raise ValueError(where + "`layout` arranges a page, and there is "
                             "no `output` for it to arrange")
        if layout not in LAYOUTS:
            raise ValueError(where + f"`layout` is {layout!r} — it is "
                             "`outline` (the default) or `table`")
        facets = table.get("facet_by", ("status",))
        facet_by = tuple(str(f) for f in (
            [facets] if isinstance(facets, str) else facets or ()))
        if "facet_by" in table and output is None:
            raise ValueError(where + "`facet_by` annotates a page's steps, "
                             "and there is no `output` for it to annotate")
        if "facet_by" in table and layout == "table":
            raise ValueError(where + "`facet_by` annotates an outline's "
                             "steps, and a `layout: table` page has none — "
                             "drop it, or the `layout`")
        out[name] = NamedPattern(name=name, match=source.strip(),
                                 blurb=str(table.get("blurb", "")).strip(),
                                 report=report, dated=ack == "dated",
                                 output=output, title=title,
                                 layout=layout, facet_by=facet_by,
                                 _set=frozenset(table), _parsed=parsed)
    if out:
        from . import consistency
        consistency.check_patterns(out, schemes, roles or {})
        _shared_pages(out, root)
    return out


LAYOUTS = ("outline", "table")


def pages(patterns: dict) -> dict[Path, list[NamedPattern]]:
    """The patterns with a page, by the page they render to, in the order
    they are declared. Several may share one: their matches merge into one
    outline (or one page of tables), headed by one title."""
    out: dict[Path, list[NamedPattern]] = {}
    for p in patterns.values():
        if p.output is not None:
            out.setdefault(Path(os.path.normpath(p.output)), []).append(p)
    return out


def _shared_pages(patterns: dict, root: Path) -> None:
    """Refuse patterns sharing a page that disagree about it. The layout is
    the page's shape, so every pattern on it has one; `title`, `blurb` and
    `facet_by` are the page's too, so at most one value is set among them,
    which the first pattern setting it supplies."""
    for path, group in pages(patterns).items():
        rel = Path(os.path.relpath(path, root)).as_posix()
        first = group[0]
        for p in group[1:]:
            if p.layout != first.layout:
                raise ValueError(
                    f"luria.yaml: patterns.{p.name}: `layout` is {p.layout}, "
                    f"and patterns.{first.name} renders to {rel} as "
                    f"{'an' if first.layout == 'outline' else 'a'} "
                    f"{first.layout} — patterns sharing an output share one "
                    f"page, so they share its layout")
        for key in ("title", "blurb", "facet_by"):
            setting = [p for p in group if key in p._set]
            for p in setting[1:]:
                mine, theirs = getattr(p, key), getattr(setting[0], key)
                if mine != theirs:
                    shown = (lambda v: repr(list(v)) if isinstance(v, tuple)
                             else repr(v))
                    raise ValueError(
                        f"luria.yaml: patterns.{p.name}: `{key}` is "
                        f"{shown(mine)}, and patterns.{setting[0].name} gives "
                        f"{rel} the {key} {shown(theirs)} — set it on one of "
                        f"them")


def _reliance(raw, schemes: dict) -> tuple[str, ...]:
    """The fields that carry dependence, each one a reference some scheme
    declares. A field nothing declares would count nothing, and a count of
    nothing reads exactly like a record where nothing depends on anything
    (DP-15)."""
    fields = [raw] if isinstance(raw, str) else list(raw)
    declared = {r.field for s in schemes.values() for r in s.references}
    if unknown := sorted({str(f) for f in fields} - declared):
        raise ValueError(
            f"luria.yaml: reliance: {', '.join(unknown)} is no reference "
            f"field any scheme declares (declared: "
            f"{', '.join(sorted(declared)) or 'none'})")
    return tuple(dict.fromkeys(str(f) for f in fields))


def _load_bearing(raw, reliance: tuple[str, ...]) -> int | None:
    """The dependents at which an undecided document is `load-bearing`. A
    threshold over a count nothing computes is a dial set to nothing, so it
    is refused without `reliance` (DP-1)."""
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        raise ValueError(f"luria.yaml: load_bearing: {raw!r} is not a "
                         f"positive whole number of dependents")
    if not reliance:
        raise ValueError("luria.yaml: load_bearing is set but `reliance` "
                         "names no field, so there are no dependents to "
                         "count — name the fields that carry dependence")
    return raw


def _chains(raw: dict, schemes: dict, root: Path,
            patterns: dict | None = None) -> dict[str, Chain]:
    """Every declared chain, checked against the schemes it walks.

    Validated here for the reason every other declaration is: a chain over a
    scheme nothing declares, or over a field that is not a reference, renders
    an empty page — and an empty page is indistinguishable from a correct
    one (DP-15). The checks are `consistency.check_chains`."""
    def listed(value) -> tuple[str, ...]:
        return tuple(str(f) for f in (
            [value] if isinstance(value, str) else value))

    specs = {name: {"scheme": str(spec.get("scheme", "")).upper(),
                    "facet_by": listed(spec.get("facet_by", ("status",))),
                    "relation": listed(spec.get("relation", "")),
                    "sibling": str(spec.get("sibling", "")),
                    "output": spec.get("output"),
                    "invariant": str(spec.get("invariant", ""))}
             for name, spec in raw.items()}
    from . import consistency
    consistency.check_chains(specs, schemes, patterns or {})
    return {name: Chain(name=name, scheme=s["scheme"],
                        relation=s["relation"],
                        sibling=s["sibling"],
                        # Optional since ADR-171: a chain means what it
                        # walks, and a publication may write its page.
                        output=root / str(s["output"]) if s["output"] else None,
                        facet_by=s["facet_by"],
                        invariant=s["invariant"],
                        blurb=str(raw[name].get("blurb", "")).strip(),
                        title=str(raw[name].get("title", "")) or name.title())
            for name, s in specs.items()}


def claims(cfg: "Config") -> list[tuple[Path, str, str]]:
    """(path, owner, key) for every path a renderer writes that is known
    from the configuration alone. A field view's pages are known only once
    the documents are read, so `views.expand` checks them against this."""
    from . import reports
    claimed = []                                    # (path, owner, key)
    for prefix, s in cfg.schemes.items():
        key = f"schemes.{prefix}"
        claimed += [(p, key, key) for p in (s.output, s.render == "index"
                                            and s.index_path) if p]
    claimed += [(cfg.reports / n, f"the status report {n}", "paths.reports")
                for n in reports.NAMES]
    claimed.append((cfg.record_doc, "the record description", "paths.docs"))
    if cfg.owns_schema:
        claimed.append((cfg.config_doc, "the configuration reference",
                        "paths.docs"))
    claimed += [(c.output, f"chains.{c.name}", f"chains.{c.name}")
                for c in cfg.chains.values() if c.output is not None]
    # A pattern page names every pattern sharing it as its owner, and the
    # first as the key to fix.
    claimed += [(v.output, v.where, v.name if v.origin else v.where)
                for v in cfg.views.values() if not v.field]
    return claimed


def _check_rendered(cfg: "Config") -> None:
    """Refuse two renderers writing one path, naming both: whichever wins
    looks exactly like a correct page (DP-15). Every renderer is gathered
    here, so none is checked against only some of the others; a field
    view's pages are checked when they are expanded (`views.expand`)."""
    taken: dict[Path, str] = {}
    for path, owner, key in claims(cfg):
        path = Path(os.path.normpath(path))
        if taken.setdefault(path, owner) != owner:
            raise ValueError(
                f"luria.yaml: {key}: `output` {cfg.rel(path)} is already "
                f"where {taken[path]} renders")


# `status` alone, and only because it has a vocabulary a scheme need not
# declare: `statuses.vocabulary` falls back to the default five. Any other
# field — `tags` since ADR-098, the successor since the ADR on explicit
# relations — is nameable exactly when the scheme declares it.
BUILT_IN_CONDITION_FIELDS = ("status",)


def _check_conditions(prefix: str, scheme) -> None:
    """Every `required_when` on a scheme, against what that scheme can
    actually say — checked once the whole scheme is assembled, because a
    condition may name a field declared in a different table.

    Shape validation alone was not enough, and the module's own reason for
    validating eagerly is why: a condition that can never hold "surfaces as
    no violations". `{ staus = ["Proposed"] }` and `{ status = ["proposed"] }`
    are the two likeliest authoring mistakes, and both used to be accepted,
    never hold, and leave the field silently never required — the exact
    outcome the declaration exists to remove (review of #172).

    Values are checked only where a closed set exists: the status vocabulary,
    and a field the scheme backs with one. A free-text field
    (`stage = ["blocked"]`) has nothing to check against, and refusing on
    that ground would forbid the ordinary case."""
    from .statuses import vocabulary as status_words
    from .vocabularies import declared as declared_values

    known = nameable(scheme)
    vocab_of = {v.field: v for v in scheme.vocabularies}

    for field, key, when in _conditions(scheme):
        where = f"luria.yaml: schemes.{prefix}.fields.{field}.{key}"
        if when.on not in known:
            raise ValueError(
                f"{where}: `{when.on}` is not a field {prefix} declares, so "
                f"the condition can never hold and `{field}` is never "
                f"{key.split('_')[0]} (nameable: {', '.join(sorted(known))})")
        allowed: tuple[str, ...] | None = None
        if when.on == "status":
            allowed = status_words(scheme)
        elif when.on in vocab_of:
            allowed = tuple(declared_values(vocab_of[when.on].values_by_name))
        if allowed is None:
            continue
        if bad := [v for v in when.values if v not in allowed]:
            raise ValueError(
                f"{where}: {', '.join(repr(v) for v in bad)} is not a value "
                f"`{when.on}` takes, so the condition can never hold and "
                f"`{field}` is never {key.split('_')[0]} "
                f"(values: {', '.join(allowed)})")


def _check_derivations(prefix: str, scheme, schemes=None) -> None:
    """Every `derive` against the scheme that declares it (#216).

    Two things the shape check cannot know on its own: whether the source is a
    field this scheme can hold, and whether it holds a *list*. Both are eager
    for the usual reason — a derivation off a field nothing carries resolves to
    nothing on every document, which reads exactly like a record with no
    findings.

    List-valued is the harder rule and the one worth stating: `first:` of a
    single value is that value, so a derivation off a scalar is a rename
    wearing a derivation's clothes, and renames belong in the frontmatter."""
    from .derive import lone_field
    plural = plural_fields(scheme)
    nameable = {*BUILT_IN_CONDITION_FIELDS, "number", *scheme.requires,
                *(r.field for r in scheme.references),
                *(v.field for v in scheme.vocabularies),
                *(f.field for f in scheme.plain_fields)}
    references = {r.field: r for r in scheme.references}
    for rule in scheme.derived:
        where = f"luria.yaml: schemes.{prefix}.fields.{rule.field}.derive"
        if rule.follow is not None:
            # The names in the template belong to the *target* scheme, and
            # which scheme that is comes from the reference being followed.
            # Both halves are checkable here and neither is checkable in
            # `derive`, which never sees a second scheme (#233).
            ref = references.get(rule.follow.field)
            if ref is None:
                raise ValueError(
                    f"{where}: `from = \"{rule.follow}\"` — `{rule.follow.field}` "
                    f"is not a reference {prefix} declares, so there is no "
                    f"document to read (references: "
                    f"{', '.join(sorted(references)) or 'none'})")
            if ref.many and rule.follow.index is None:
                raise ValueError(
                    f"{where}: `{rule.follow.field}` holds several references, "
                    f"so `from` has to say which — write "
                    f"`{rule.follow.field}[0]` for the first")
            if not ref.many and rule.follow.index is not None:
                raise ValueError(
                    f"{where}: `{rule.follow.field}` holds one reference, so "
                    f"`from = \"{rule.follow}\"` indexes something that is not "
                    f"a list — write `{rule.follow.field}`")
            _check_target_fields(where, rule, ref, schemes,
                                 many=rule.field in plural)
            continue
        for name in rule.sources:
            if name not in nameable:
                raise ValueError(
                    f"{where}: `{name}` is not a field {prefix} declares, so "
                    f"`{rule.field}` resolves to nothing on every document "
                    f"(nameable: {', '.join(sorted(nameable))})")
        # The scalar-rename rule, narrowed to where it still bites. A template
        # that builds something — `"LIT-{first_author}-{number}"` — reads
        # single-valued fields legitimately. A template that is *only* a
        # single-valued field copies it under a second name, which is the
        # rename this refused before templates existed.
        #
        # It does not apply across a reference: `"{published}"` off the
        # document `source[0]` names is not a second name for this document's
        # field, it is the only way to read the other one's.
        if lone_field(rule.template) and rule.sources[0] not in plural:
            raise ValueError(
                f"{where}: `{rule.template}` is just `{rule.sources[0]}` under "
                f"another name — a template that reads one single-valued field "
                f"and nothing else renames a field rather than deriving one")
        _check_cardinality(where, rule, plural, rule.field in plural, prefix)


def _check_cardinality(where: str, rule, source_plural: set, declared_many: bool,
                       owner: str) -> None:
    """A whole-field derivation holds exactly what its source holds.

    Checked rather than inferred, and the reason is the loader: a followed
    derivation reads a field on another scheme, which may not be assembled
    when this one's fields are compiled. So `many` is written down and both
    ways of disagreeing with the source are refused here, where every scheme
    exists.

    Refusing both directions is the point. A missing `many` used to be
    accepted and was silent: the field resolved to a list, `contract.values_of`
    read a list on a scalar field as no values at all, and every page the
    scheme groups by that field stopped being written — nothing failed, the
    directory just emptied (ADR-107, #276)."""
    from .derive import whole_field
    if not whole_field(rule.template):
        return
    source = rule.sources[0]
    if source in source_plural and not declared_many:
        raise ValueError(
            f"{where}: `{source}` on {owner} holds a list and "
            f"`{rule.template}` reads the whole field, so `{rule.field}` "
            f"holds a list too — declare `many`. Without it the value "
            f"resolves as a list against a contract that says one value, "
            f"which reads as no values at all and quietly empties every view "
            f"that groups by the field")
    if declared_many and source not in source_plural:
        raise ValueError(
            # The literal `derive =` value, never `rule.spec` — that also
            # names the followed reference, which was written on its own
            # line, and quoting it prints backticks inside a quoted string.
            f"{where}: `many` says `{rule.field}` holds a list, but "
            f"`{source}` on {owner} holds one value and "
            f"`derive = \"{rule.template}\"` reads it whole — drop `many`")


def plural_fields(scheme) -> set[str]:
    """Every field of a scheme that holds a list, whatever table declares it."""
    return {*(v.field for v in scheme.vocabularies if v.many),
            *(r.field for r in scheme.references if r.many),
            *(f.field for f in scheme.plain_fields if f.many)}


def _check_target_fields(where: str, rule, ref, schemes, many: bool = False) -> None:
    """A followed template against the scheme it actually renders against.

    Takes the schemes being built rather than reading `current()`: this runs
    *during* load, and asking the loader for the config it is still assembling
    recurses until the stack ends.

    A field naming several schemes (#160) follows into whichever one the code
    names, so the template is checked against each: a source only some of
    them can hold resolves to nothing on every document that lands in the
    others, which reads exactly like a record with nothing to derive.

    Skipped when the target is a scheme this project does not declare — a
    remote, or a prefix configured elsewhere — because there is nothing local
    to check the names against and refusing would forbid a legitimate shape."""
    for prefix in ref.scheme:
        target = (schemes or {}).get(prefix)
        if target is None:
            continue
        nameable = {*BUILT_IN_CONDITION_FIELDS, "number", *target.requires,
                    *(r.field for r in target.references),
                    *(v.field for v in target.vocabularies),
                    *(f.field for f in target.plain_fields),
                    *(d.field for d in target.derived)}
        for name in rule.sources:
            if name not in nameable:
                raise ValueError(
                    f"{where}: `{name}` is not a field {prefix} declares, and "
                    f"`from = \"{rule.follow}\"` reads a {prefix} document — "
                    f"so `{rule.field}` resolves to nothing on every document "
                    f"(nameable: {', '.join(sorted(nameable))})")
        # Against the TARGET's cardinality, which is the whole reason this is
        # a declaration rather than an inference: the scheme holding the
        # source is not this one, and is not necessarily assembled yet when
        # it is compiled.
        _check_cardinality(where, rule, plural_fields(target), many, prefix)


def _alias_template(prefix: str, raw) -> str:
    """A scheme's `alias` template, validated for shape where it is read.

    Two things are checkable without any document: that the template renders
    at all, and that it starts with this scheme's prefix. The prefix matters
    because every reference scanner in luria finds a code by its prefix
    first — a spelling that does not carry one is unreachable however well it
    resolves, which is the quiet kind of failure eager validation exists to
    prevent (#219)."""
    template = str(raw or "").strip()
    if not template:
        return ""
    where = f"luria.yaml: schemes.{prefix}.alias"
    try:
        template.format_map(_Probe())
    except (ValueError, IndexError) as exc:
        raise ValueError(f"{where}: {template!r} is not a template "
                         f"`str.format` can render ({exc})") from exc
    if not template.startswith(f"{prefix}-"):
        raise ValueError(
            f"{where}: {template!r} does not start with '{prefix}-', so no "
            f"reference scanner would find it — a spelling luria cannot see "
            f"resolves for nobody")
    return template


class _Probe(dict):
    """Answers to any name, so a template's *shape* can be checked without a
    document. Indexing and attribute access have to work too, since
    `{authors[0]}` and `{date.year}` are ordinary template spellings."""

    def __missing__(self, key):
        return self

    def __getitem__(self, key):
        return self

    def __getattr__(self, name):
        return self

    def __format__(self, spec):
        return ""


def _conditions(scheme):
    """Every (field name, condition) this scheme declares, across the tables
    a condition can be written in."""
    for group in (scheme.references, scheme.vocabularies, scheme.plain_fields):
        for entry in group:
            for key in ("required_when", "forbidden_when"):
                if (when := getattr(entry, key)) is not None:
                    yield entry.field, key, when


def _no_templates(prefix: str, raw) -> None:
    """`schemes.X.templates`, from 1.23.0, is gone: a value page is a view's
    page now, and only a view's (ADR-147). Refused with the replacement
    rather than ignored, which would quietly drop the project's pages."""
    if raw:
        raise ValueError(
            f"luria.yaml: schemes.{prefix}.templates is gone — a value page "
            "exists only because a view renders it. Declare one per field: "
            f"`views: {{NAME: {{template: luria:scheme-value.md.j2, each: "
            f"{prefix}.FIELD, output: <dir>/{{term}}.md}}}}`, naming your own "
            "template in place of luria's")


# The keys that gave a status word a meaning luria read (ADR-167), and
# what a record writes instead. Refused rather than ignored, so a record
# still naming one hears that the meaning moved (DP-001).
def _refuse_meaning_keys(raw: dict) -> None:
    """Refuse every old status key at once, grouped by key: a record that
    still names them fixes them all from one run, not one per run."""
    found: dict[str, list[str]] = {}
    for prefix, spec in raw.items():
        for gone in _NO_MEANING:
            if isinstance(spec, dict) and gone in spec:
                found.setdefault(gone, []).append(f"schemes.{prefix}.{gone}")
    if not found:
        return
    lines = [f"  - {', '.join(where)}: "
             f"{_NO_MEANING[gone].format(prefix='<PREFIX>')}"
             for gone, where in found.items()]
    raise ValueError(
        "luria.yaml: these keys are refused — no status word has built-in "
        "meaning (ADR-167):\n" + "\n".join(lines) + "\n"
        "luria's `2.2.x` branch has the `luria upgrade` that writes each one "
        "as a declaration; "
        "run it there, then delete the keys. How, either way: "
        f"{DOCS_URL}how-to/declared-meanings.md")


_NO_MEANING = {
    "active": "name the words in force in a status group "
              "(`schemes.{prefix}.fields.status.groups`) and select that group "
              "where a view or pattern reads it",
    "also_citable": "the citation check is a reported pattern the record "
                    "declares — a `citable` status group and a pattern named "
                    "`retired-citations`",
    "retires_on": "state which statuses retire a document on the successor "
                  "reference, as `schemes.{prefix}.references.<successor>."
                  "required_when: {{status: [...]}}`",
}


def _schemes(raw: dict, root: Path, scaffolding: bool = False,
             vocabularies: dict | None = None,
             vocabulary_meta: dict | None = None,
             remotes: tuple[str, ...] = ()) -> dict[str, Scheme]:
    """Every declared scheme, with the cross-scheme checks that need them all.

    A reference naming a scheme that does not exist is a config error, and it
    can only be caught once the whole family is known — so it happens here
    rather than in `_references`, which sees one table at a time."""
    schemes = {}
    vocabularies = vocabularies or {}
    _refuse_meaning_keys(raw)
    for prefix, spec in raw.items():
        # `tags` is a field too. A scheme names WHICH of its fields is its
        # primary taxonomy — the one whose values head the index and get a
        # page each — and that is a rendering choice about this scheme, not
        # a property of the field: a world-bible's axis is `worlds`
        # (ADR-098). A scheme naming none has no taxonomy, and renders
        # none.
        for gone, goes in (("tags", "fields.tags.vocabulary"),
                           ("tag_groups", "fields.<field>.groups")):
            if gone in spec:
                raise ValueError(
                    f"luria.yaml: schemes.{prefix}.{gone} is not a key — "
                    f"it belongs to the field it describes, at "
                    f"`schemes.{prefix}.{goes}`")
        axis = str(spec.get("axis", "") or "")
        # A reference heads an index as well as a vocabulary field does: the
        # targets are the values, titled by their own documents.
        declared_fields = (set(spec.get("fields") or {})
                           | set(spec.get("references") or {}))
        if axis and axis not in declared_fields and not scaffolding:
            raise ValueError(
                f"luria.yaml: schemes.{prefix}.axis names {axis!r}, which "
                f"{prefix} does not declare under `fields:` or "
                f"`references:` — an axis is one of the scheme's own fields "
                f"(declared: {', '.join(sorted(declared_fields)) or 'none'})")
        # `status` is a field like any other — `fields.status.vocabulary` is
        # where its vocabulary is named, and the only place. A second
        # `statuses:` key beside it could disagree with the field, and did:
        # `statuses.declared` read one while `statuses.undeclared` read the
        # other, so a scheme could render a status legend and be reported as
        # having no status check at the same time. What stays privileged is
        # `active:` — WHICH word means in force — and that names a word, not
        # a vocabulary.
        if "statuses" in spec:
            raise ValueError(
                f"luria.yaml: schemes.{prefix}.statuses is not a key — "
                f"`status` is a field, so name its vocabulary once, at "
                f"`schemes.{prefix}.fields.status.vocabulary: "
                f"{spec['statuses']}`")
        statuses_vocab = str(((spec.get("fields") or {}).get("status") or {})
                             .get("vocabulary", "") or "")
        _no_templates(prefix, spec.get("templates"))
        schemes[prefix] = Scheme(
            prefix=prefix,
            dir=root / spec["dir"],
            title=str(spec.get("title", "")).strip(),
            blurb=str(spec.get("blurb", "")).strip(),
            axis=axis,
            successor=str(spec.get("successor", "") or ""),
            influence=str(spec.get("influence", "") or ""),
            render=spec.get("render", ""),
            output=root / spec["output"] if spec.get("output") else None,
            allocate=spec.get("allocate", "filing"),
            cite=_cite(prefix, spec),
            alias=_alias_template(prefix, spec.get("alias", "")),
            titles_generalize=bool(spec.get("titles_generalize", False)),
            heading=_heading_template(prefix, spec.get("heading")),
            requires=tuple(spec.get("requires", ())),
            statuses_vocab=statuses_vocab,
            vocab_values=vocabularies,
            references=(refs := _references(prefix, spec.get("references", {}))),
            **dict(zip(("vocabularies", "plain_fields", "derived",
                        "tag_groups"),
                       _fields(prefix, spec.get("fields", {}),
                               root / spec["dir"], root, refs,
                               scaffolding, vocabularies,
                               vocabulary_meta))),
            field_groups=_field_groups(prefix, spec.get("field_groups", {})),
            uniform_ok=(spec.get("uniform_ok") or None),
            uniform_share=float(spec.get("uniform_share", 1.0)),
        )
    # Which cross-scheme declarations are wrong is decided by rules
    # (`luria/consistency.py`); the order they are raised in is this loop's.
    from . import consistency
    unknown = consistency.unknown_targets(schemes, remotes)
    for prefix, scheme in schemes.items():
        _check_conditions(prefix, scheme)
        _check_derivations(prefix, scheme, schemes)
        if prefix in unknown:
            raise ValueError(unknown[prefix])
    # After the loop above, so that a converse naming an undeclared scheme is
    # reported as the missing scheme rather than as a missing field on it.
    consistency.check_references(schemes, remotes)
    return schemes


def _site(raw: dict, root: Path) -> Site:
    """The site settings, with every unset key derived from `issue_url`.

    A non-GitHub (or absent) issue URL derives nothing: the title falls back
    to the directory name and the two URLs stay empty, which `luria site`
    reports rather than guessing at."""
    spec = raw.get("site", {})
    m = GITHUB_ISSUE_RE.match(raw.get("issue_url", "") or "")
    owner, repo = m.groups() if m else ("", "")
    return Site(
        title=spec.get("title") or repo or root.name,
        # GitHub Pages' own default for a project site. Quartz wants it
        # without the scheme.
        base_url=spec.get("base_url")
        or (f"{owner.lower()}.github.io/{repo}" if owner else ""),
        # `HEAD` rather than a branch name: one fewer projection to keep in
        # step with whatever the default branch is called (DP-3).
        source_url=spec.get("source_url")
        or (f"https://github.com/{owner}/{repo}/blob/HEAD" if owner else ""),
        exclude=tuple(spec.get("exclude", ())),
        publish=bool(spec.get("publish", True)),
        icon=root / spec["icon"] if spec.get("icon") else None,
        logo=root / spec["logo"] if spec.get("logo") else None,
        logo_dark=root / spec["logo_dark"] if spec.get("logo_dark") else None,
        theme=spec.get("theme", {}) or {},
        page_title=_code_title_template("luria.yaml: site.page_title",
                                        spec.get("page_title"), "page title"),
        social_cards=_site_bool(spec, "social_cards", True),
    )


def _site_bool(spec: dict, key: str, default: bool) -> bool:
    """A `site` switch, refused by name unless it is a real boolean: a quoted
    `"false"` is truthy, and would publish what the record asked to drop."""
    value = spec.get(key, default)
    if not isinstance(value, bool):
        raise ValueError(f"luria.yaml: site.{key} must be true or false, "
                         f"not {value!r}")
    return value


@lru_cache(maxsize=1)
def current() -> Config:
    """The config for this process. Cached because every module wants it and
    re-reading per call would make the file's mtime a source of skew."""
    return load()


def reset() -> None:
    """Drop the cache — for tests that point `LURIA_ROOT` at a fixture."""
    current.cache_clear()
    forget_documents()


# Config text standing in for a root's `luria.yaml` while `rooted(root, text)`
# runs: a migration reads a record through a config it has not written yet.
_STAND_IN: dict[Path, str] = {}


@contextmanager
def rooted(root: Path, text: str | None = None):
    """Run a block with `root` as the current project, then put it back.

    `load(root)` already builds any project's config, but that is not enough
    to *operate* on one: the modules underneath — `doc_refs.link_base`,
    `edges.graph`, the renderers — call `current()` for themselves, by design,
    since threading a config through every call site would be its own kind of
    mess. So switching projects means switching the global, and the honest
    thing is to make that a bounded, restoring operation with a name rather
    than have callers set the environment variable and hope.

    Reentrant by construction: the previous value is captured and restored,
    including its absence. `text`, when given, is read as the project's
    config in place of its `luria.yaml` for the length of the block — how
    a migration reads a record through the config it is about to write."""
    before = os.environ.get("LURIA_ROOT")
    resolved = Path(root).resolve()
    os.environ["LURIA_ROOT"] = str(resolved)
    if text is not None:
        _STAND_IN[resolved] = text
    reset()
    try:
        yield current()
    finally:
        _STAND_IN.pop(resolved, None)
        if before is None:
            os.environ.pop("LURIA_ROOT", None)
        else:
            os.environ["LURIA_ROOT"] = before
        reset()
