"""Publishing on the hub itself (F5-6): the provider of a hub without Zenodo.

LocalPublicationProvider is a DepositionProvider of the dataset feature
(dataset's publication.py), next to zenodo. A dataset it publishes gets an
identifier of the hub's own, scheme "local", instead of a DOI: no prefix
anybody registered, so it never claims to be one (01-diseno-spl.md §7.1).

The identifier is the dataset's public id (dataset's public_ids.py, CO-5),
the ULID every dataset has had since it was made, so its landing is
dataset's canonical /records/<public_id>/: the same page, metadata and
tombstone the /doi landings serve, at one address, and nothing of this
feature's own answers it.

Nothing is deposited anywhere: the files stay in the hub's store, where
hubfile serves them, and the record is the dataset's row. So opening a
record names its identifier, publishing it is the dataset taking that
identifier, and there is never a draft to delete or a record to update: the
landing reads the dataset as it is.
"""

from flask import has_request_context, url_for

from splent_io.splent_feature_dataset.publication import (
    Deposit,
    DepositionProvider,
    DepositPackage,
    ProviderValidationError,
    Record,
)
from splent_io.splent_feature_dataset.urls import site_root

#: The scheme of what this provider mints, in DataSet.pid_scheme.
SCHEME = "local"


def landing_url(pid: str) -> str:
    """The landing of ``pid``, dataset's /records/<public_id>/: from the
    request's own host inside one, and outside it from the settings, as
    dataset builds its own addresses (its urls.site_root)."""
    if has_request_context():
        return url_for("dataset.record", pid=pid, _external=True)
    return f"{site_root()}/records/{pid}/"


class LocalPublicationProvider(DepositionProvider):
    """Publishes a dataset on the hub, under an identifier of its own."""

    name = "local_publication"
    label = "this hub"
    pid_scheme = SCHEME

    def create(self, deposit: Deposit) -> str:
        """The record of the dataset ``deposit`` describes, named by its
        public id: its identifier once it is published."""
        from splent_framework.db import db

        from splent_io.splent_feature_dataset.models import DataSet

        dataset = (
            db.session.get(DataSet, deposit.dataset_id) if deposit.dataset_id else None
        )
        if dataset is None:
            raise ProviderValidationError("There is no dataset to publish.")
        return dataset.public_id

    def upload(self, record_id: str, package: DepositPackage) -> None:
        """The files stay in the hub's store, whose manifest made the
        package: nothing goes anywhere."""

    def publish(self, record_id: str) -> Record:
        return Record(
            record_id=record_id, published=True, pid=record_id, pid_scheme=SCHEME
        )

    def fetch_record(self, record_id: str) -> Record:
        """Published once a dataset holds it as its identifier."""
        from splent_io.splent_feature_dataset.models import DataSet

        published = (
            DataSet.query.filter_by(pid=record_id, pid_scheme=SCHEME).first()
            is not None
        )
        return Record(
            record_id=record_id,
            published=published,
            pid=record_id if published else None,
            pid_scheme=SCHEME,
        )

    def delete_unpublished(self, record_id: str) -> None:
        """No draft is kept anywhere: the dataset's row is all there is."""

    def update_metadata(self, record_id: str, deposit: Deposit) -> None:
        """The landing reads the dataset as it is: nothing to send."""

    def landing_url(self, pid: str) -> str:
        return landing_url(pid)
