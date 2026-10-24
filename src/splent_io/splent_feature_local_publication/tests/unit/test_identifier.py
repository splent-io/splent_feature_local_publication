"""The identifier local_publication mints: a ULID, no DOI."""

import re

from flask import Flask

from splent_io.splent_feature_dataset.publication import accept_provider
from splent_io.splent_feature_local_publication.services import (
    ALPHABET,
    SCHEME,
    LocalPublicationProvider,
    new_identifier,
)

ULID = re.compile(rf"[0-7][{ALPHABET}]{{25}}")


def test_an_identifier_is_a_ulid_of_crockfords_alphabet():
    identifier = new_identifier()

    assert ULID.fullmatch(identifier)
    assert not set("ILOU") & set(identifier)


def test_identifiers_differ_and_sort_by_when_they_were_minted():
    minted = [new_identifier() for _ in range(200)]

    assert len(set(minted)) == 200
    # The first ten characters are the millisecond: never going back.
    assert [m[:10] for m in minted] == sorted(m[:10] for m in minted)


def test_it_never_looks_like_a_doi():
    assert not new_identifier().startswith("10.")


def test_it_is_a_provider_of_identifiers_of_the_hubs_own():
    accept_provider(Flask(__name__), LocalPublicationProvider)

    assert LocalPublicationProvider.name == "local_publication"
    assert LocalPublicationProvider.pid_scheme == SCHEME == "local"
