"""Publishing on the hub itself (F5-6): the provider of a hub without Zenodo.

LocalPublicationProvider is a DepositionProvider of the dataset feature
(dataset's publication.py), next to zenodo. A dataset it publishes gets an
identifier of the hub's own, scheme "local", instead of a DOI: no prefix
anybody registered, so it never claims to be one (01-diseno-spl.md §7.1). Its
landing is /records/<pid>/ on the hub (routes.py), the same page, metadata
and tombstone the /doi landings serve.

Nothing is deposited anywhere: the files stay in the hub's store, where
hubfile serves them, and the record is the dataset's row. So opening a
record mints its identifier, publishing it is the dataset taking that
identifier, and there is never a draft to delete or a record to update: the
landing reads the dataset as it is.
"""

import os
import secrets
import time

from flask import current_app, has_request_context, url_for

from splent_io.splent_feature_dataset.publication import (
    Deposit,
    DepositionProvider,
    DepositPackage,
    Record,
)

#: The scheme of what this provider mints, in DataSet.pid_scheme.
SCHEME = "local"

#: Crockford's base 32: no I, L, O or U, so an identifier read aloud or
#: copied by hand is not mistaken for another.
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def new_identifier() -> str:
    """A ULID: the milliseconds since 1970 in 48 bits, then 80 random ones,
    26 characters of Crockford's base 32.

    It sorts by the time it was minted, names neither the dataset nor its
    owner, and cannot be guessed from another one. CO-5 plans a public id
    of the same shape for every dataset; a local identifier can become it.
    """
    value = (time.time_ns() // 1_000_000) << 80 | secrets.randbits(80)
    return "".join(ALPHABET[(value >> shift) & 31] for shift in range(125, -1, -5))


def landing_url(pid: str) -> str:
    """The landing of ``pid``: from the request's own host inside one, and
    outside it from PREFERRED_URL_SCHEME and SERVER_NAME, as dataset builds
    the /doi landings."""
    if has_request_context():
        return url_for("local_publication.record", pid=pid, _external=True)
    config = current_app.config
    scheme = (
        os.getenv("PREFERRED_URL_SCHEME")
        or config.get("PREFERRED_URL_SCHEME")
        or "http"
    )
    server = config.get("SERVER_NAME") or os.getenv("SERVER_NAME") or "localhost"
    return f"{scheme}://{server}/records/{pid}/"


class LocalPublicationProvider(DepositionProvider):
    """Publishes a dataset on the hub, under an identifier of its own."""

    name = "local_publication"
    label = "this hub"
    pid_scheme = SCHEME

    def create(self, deposit: Deposit) -> str:
        return new_identifier()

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
