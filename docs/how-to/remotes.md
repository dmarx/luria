# How to reference remote knowledge

Use a remote when the local record depends on identities owned elsewhere.

A remote reference is a prefix, a delimiter and a uid: the prefix names the remote, the uid is whatever that remote's identifiers look like ([ADR-024](../../record/decisions.d/ADR-024.md)). Luria reads remotes as public URLs over HTTPS, with deliberately no credential path, so what CI resolves is what any reader can follow ([ADR-016](../../record/decisions.d/ADR-016.md)).

## Another Luria record

Declare a remote prefix for the foreign record:

```yaml
remotes:
  LU:
    name: luria
    repo: dmarx/luria
    ref: main
```

Local citations can then compose the remote prefix with the foreign scheme/code — `LU-ADR-013` — rather than pretending the object is local. `luria link --fix` links each one to the URL the remote constructs.

## Arbitrary identifier namespace

For identifiers such as arXiv IDs or issue keys, give the remote a `uid` pattern and a `url` template over its capture groups:

```yaml
remotes:
  ARXIV:
    uid: '(\d{4})[.:](\d{4,5})'
    url: https://arxiv.org/abs/{1}.{2}
```

A citation written as a code, `ARXIV-2301.00001`, is then a checked reference: `luria link --fix` links it to the constructed URL. Hand-written URLs are not rewritten. A link whose text is a remote code but whose target is not the constructed URL is reported under `hand-written-urls`, and `url-ok:` acknowledges a deliberate one. See the [configuration reference](../configuration.md) for the rest of a remote's keys.

## Refresh/check remote knowledge

```console
$ luria remotes
```

lists every foreign code the record cites, per remote, with the URL it resolves to and the evidence behind it. The flags:

- `luria remotes --refresh` discovers each GitHub remote's actual filenames into `remotes.lock.json` and re-observes pinned content,
- `luria remotes --check` HEAD-probes every cited URL and reports what a reader would find — it needs the network, and it is a report, never a failure,
- `luria remotes --pin [CODE]` endorses remote content by hash (below),

`remotes.lock.json` is committed, so CI and offline checkouts resolve identically. The lint only reads it, and in CI the writes run where merges serialize, not on every branch ([ADR-112](../../record/decisions.d/ADR-112.md)). [`luria remotes`](../cli.md#luria-remotes) has the full behavior.

## Check that an identifier names the right paper

A remote tells luria where a code points, not whether the paper there is the
one the document means. That check asks a metadata host such as arXiv or
Crossref, so it is not in core: it is the `luria-sources` extension, which
a record turns on under `extensions.sources` in `luria.yaml`. Its README
covers the settings, the network policy and `luria-sources resolve`; see
[`extensions/luria-sources`](../../extensions/luria-sources/README.md) and
[CI](ci.md#identifier-verification).

## Pin content when identity alone is not enough

When your claim depends on the actual content of a foreign source rather than merely its continued existence, pin it ([ADR-066](../../record/decisions.d/ADR-066.md)). For a remote code:

```console
$ luria remotes --pin LU-ADR-001
LU-ADR-001: pinned at sha256:08973b257786…
wrote remotes.lock.json
```

For an arbitrary URL, register it with a `pin:` directive where it is cited, then run a bare `luria remotes --pin`:

```markdown
<!-- pin: https://spec.example/v1.html — the spec this implements -->
We follow [the spec](https://spec.example/v1.html).
```

A later upstream content change then becomes a local finding: once `luria remotes --refresh` re-observes the content, `luria lint` reports it under `remote-drift`. Review the change and run `luria remotes --pin CODE` again to re-endorse it; a bare `--pin` never re-endorses drifted content. [Comment directives](../directives.md) covers `pin:`.

That extends truth maintenance beyond repository boundaries.
