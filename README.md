# splent_feature_local_publication

The `local_publication` feature of a [SPLENT](https://splent.io) product line.

A SPLENT feature is a Python package that a product composes with others:
its models, routes, services, templates and hooks are registered when the
product starts. What this feature provides and requires is listed in the
`[tool.splent.contract]` section of `pyproject.toml`, which
`splent feature:contract --write` keeps in sync with the source.

This one publishes a hub's datasets on the hub itself, for a hub without
Zenodo (F5-6 of the OpenHubs plan). It is a publication provider of the
`dataset` feature (dataset's `DepositionProvider`, 0.7.0 and later), next to
`zenodo`, and owns no table: what it publishes are dataset's rows.

## What a publication gives a dataset

- An identifier of the hub's own, `pid_scheme = "local"`: a ULID (26
  characters of Crockford's base 32, sorted by the time it was minted, that
  names neither the dataset nor its owner). It is no DOI and never looks
  like one: a DOI with a prefix nobody registered would be a false one.
- Its landing at `/records/<pid>/`, which answers what dataset's
  `/doi/<doi>/` answers: the page, the FAIR metadata by content negotiation
  (JSON-LD, Turtle, DataCite), and the tombstone of a withdrawn dataset.
  The metadata names the landing as the identifier's address, never
  doi.org, and the pages call it an ID, not a DOI.
- Its files where hubfile keeps them: nothing is deposited anywhere, and
  their addresses are hubfile's `/hubfiles/raw/<id>/<name>`.

API v1's publish answers it with `doi` null and the identifier in `pid`,
`pid_scheme` and `landing_url`. A metadata change needs no sync: the
landing reads the dataset as it is.

## Use it in a product

```bash
splent feature:add splent_feature_local_publication
```

A product that installs zenodo as well publishes each dataset through one of
them: the one the publication asks for, else dataset's
`DATASET_PUBLICATION_PROVIDER`, else the only one installed. A dataset keeps
the provider it was published through, its new versions included.

The OpenHubs model gets the node with the change in
`docs/openhubs_spl.uvl.patch`: `publicacion` becomes a mandatory or-group of
`zenodo` and `local_publication`, with `local_publication => dataset`.

## Develop

```bash
splent feature:test splent_feature_local_publication
splent feature:contract splent_feature_local_publication
```

No product declares it yet, so its tests run in a neutral app, which needs
the dataset release that has the provider interface (0.7.0): until it is
out, add `--with dataset --with hubfile`.

## Release

```bash
splent feature:release splent_feature_local_publication --dry-run --bump patch
splent feature:release splent_feature_local_publication
```

The first command rehearses the release and changes nothing. The second
publishes it to the git forge and to PyPI, and a PyPI version is permanent.
