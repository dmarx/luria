# extensions/luria-sources/luria_sources/settings.py
"""`extensions.sources` in luria.yaml, read and checked.

    extensions:
      sources:
        network: auto            # auto | never | require
        titles:
          ARXIV:
            url: "https://export.arxiv.org/api/query?id_list={1}.{2}"
            pattern: "<entry>.*?<title>(.*?)</title>"
          DOI:
            url: "https://api.crossref.org/works/{uid}"
            pattern: '"title":\\s*\\[\\s*"(.*?)"'

`titles` is keyed by a remote core already declares. The remote's `uid`
pattern supplies the capture groups `url` places, and its prefix, lowercased,
names the frontmatter field that holds the identifier (`arxiv:`). The recipe
is declared, not guessed per host: only the project can vouch that a URL
serves metadata in a shape worth trusting, and a guess that stops matching
when a provider changes its response fails silently.

`network` says whether the lint may ask about what the lockfile has no
answer for. `auto` asks, and reports the identifier unchecked when it
cannot. `never` answers only from the lockfile, for a hermetic build.
`require` makes an identifier nothing could check a failure, so a green build
means the references were verified, not just remembered.
"""
from __future__ import annotations

from dataclasses import dataclass

from luria.config import current

NAME = "sources"
POLICIES = ("auto", "never", "require")


@dataclass(frozen=True)
class Recipe:
    url: str          # over `{uid}` and the remote's uid groups `{1}`, `{2}`…
    pattern: str      # first capture group is the title, `re.DOTALL`


@dataclass(frozen=True)
class Settings:
    network: str
    titles: dict[str, Recipe]


def parse(raw: dict) -> Settings:
    """The settings, or a ValueError that names the key at fault."""
    where = f"luria.yaml: extensions.{NAME}"
    unknown = sorted(set(raw) - {"network", "titles"})
    if unknown:
        raise ValueError(f"{where}: unknown key(s) {unknown}; it takes "
                         "`network` and `titles`")
    network = str(raw.get("network", "auto"))
    if network not in POLICIES:
        raise ValueError(f"{where}.network: {network!r} is not one of "
                         f"{', '.join(POLICIES)}")
    remotes = current().remotes
    titles: dict[str, Recipe] = {}
    for prefix, spec in (raw.get("titles") or {}).items():
        key = str(prefix).upper()
        here = f"{where}.titles.{key}"
        if key not in remotes:
            raise ValueError(f"{here}: no remote `{key}` is declared under "
                             "`remotes`, so nothing says what its identifiers "
                             "look like")
        if not isinstance(spec, dict) or set(spec) != {"url", "pattern"}:
            raise ValueError(f"{here}: takes exactly `url` and `pattern`")
        titles[key] = Recipe(str(spec["url"]), str(spec["pattern"]))
    return Settings(network, titles)


def current_settings() -> Settings:
    """This record's settings. Empty when it does not name the extension, in
    which case there is nothing to ask about."""
    return parse(current().extensions.get(NAME) or {})
