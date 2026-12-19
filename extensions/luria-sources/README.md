<!-- extensions/luria-sources/README.md -->
# luria-sources

A [luria](https://github.com/dmarx/luria) extension that checks whether a
document's identifier names the document it claims to. For example, it
catches an `arxiv: 2305.10755` filed under the PaLM 2 report when that
identifier resolves to a paper on quantum secret sharing.

Core luria never asks a third party what an identifier is. This package does,
and only for a record that opts in.

## Install and turn on

It is not on PyPI yet, so install it from luria's repository:

```bash
pip install "luria-sources @ git+https://github.com/dmarx/luria#subdirectory=extensions/luria-sources"
```

```yaml
# luria.yaml
extensions:
  sources:
    network: auto          # auto | never | require
    titles:
      ARXIV:
        url: "https://export.arxiv.org/api/query?id_list={1}.{2}"
        pattern: "<entry>.*?<title>(.*?)</title>"
      DOI:
        url: "https://api.crossref.org/works/{uid}"
        pattern: '"title":\s*\[\s*"(.*?)"'
```

Each key under `titles` names a remote already declared under `remotes`.
That remote's `uid` pattern supplies `{1}`, `{2}`… and its prefix, in lower
case, is the frontmatter field that holds the identifier (`arxiv:`).

- `luria lint` reports `source-mismatch` and `source-unchecked`. `fail_on`,
  `baseline` and `mute` accept both class names. `network: require` fails
  `source-unchecked` without `fail_on` naming it.
- `luria-sources resolve [ARXIV ...]` asks each host and writes the answers
  to `remotes.lock.json` under `titles`. Run it where merges serialize, not
  on every branch.
- A `source-ok: <uid>` comment acknowledges a deliberate divergence, such as
  a nickname or a trimmed subtitle.

## Coming from luria 2.0

| luria 2.0 | here |
|---|---|
| `lint.network` | `extensions.sources.network` |
| `remotes.X.uris.title` | `extensions.sources.titles.X.url` |
| `remotes.X.title_re` | `extensions.sources.titles.X.pattern` |
| `luria remotes --resolve` | `luria-sources resolve` |

The lockfile's `titles` section is unchanged, so existing answers carry over.
luria refuses to load `lint.network` and `title_re`, and each refusal names
where the key went. A leftover `uris.title` loads but does nothing; delete it.
