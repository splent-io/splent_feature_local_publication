"""The identifier local_publication publishes under, and its landing: a
dataset's public id at dataset's /records/<public_id>/, no DOI."""

import pytest
from flask import Flask

from splent_io.splent_feature_dataset.publication import (
    Deposit,
    ProviderValidationError,
    accept_provider,
)
from splent_io.splent_feature_local_publication.services import (
    SCHEME,
    LocalPublicationProvider,
    landing_url,
)

PUBLIC_ID = "01JBX0K3Q8ZV5N6W2D4H7T9R1C"


def test_it_is_a_provider_of_identifiers_of_the_hubs_own():
    accept_provider(Flask(__name__), LocalPublicationProvider)

    assert LocalPublicationProvider.name == "local_publication"
    assert LocalPublicationProvider.pid_scheme == SCHEME == "local"


def test_the_landing_is_datasets_canonical_one_outside_a_request(monkeypatch):
    # The deployment names its address in the environment, never in the
    # app's config (splent_framework.urls).
    monkeypatch.setenv("SERVER_NAME", "hub.example.org")
    monkeypatch.setenv("PREFERRED_URL_SCHEME", "http")
    app = Flask(__name__)

    with app.app_context():
        assert landing_url(PUBLIC_ID) == f"http://hub.example.org/records/{PUBLIC_ID}/"


def test_its_record_is_published_under_the_identifier_it_was_opened_with():
    record = LocalPublicationProvider().publish(PUBLIC_ID)

    assert (record.published, record.pid, record.pid_scheme) == (
        True,
        PUBLIC_ID,
        "local",
    )
    assert not record.pid.startswith("10.")


def test_a_deposit_of_no_dataset_opens_no_record():
    deposit = Deposit(
        title="t", description="", creators=(), keywords=(), license="CC-BY-4.0"
    )

    with pytest.raises(ProviderValidationError):
        LocalPublicationProvider().create(deposit)
