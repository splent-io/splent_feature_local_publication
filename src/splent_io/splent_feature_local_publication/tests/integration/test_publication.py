"""Publishing on the hub itself (F5-6): a dataset published through
local_publication has an identifier of the hub's own, no DOI, and its
landing at /records/<pid>/, the page, metadata and tombstone dataset serves
at /doi/<doi>/."""

import json
import re

import pytest
from splent_framework.db import db

from splent_io.splent_feature_dataset.models import DataSet, DatasetStatus
from splent_io.splent_feature_dataset.services import DataSetService
from splent_io.splent_feature_local_publication.services import ALPHABET

ULID = re.compile(rf"[{ALPHABET}]{{26}}")


@pytest.fixture
def published(test_client, make_user, make_draft):
    """A dataset published on the hub: its id and its identifier."""
    with test_client.application.app_context():
        dataset = make_draft(make_user())
        pid = DataSetService().publish(dataset)
        return dataset.id, pid


def _dataset(test_client, dataset_id) -> DataSet:
    return db.session.get(DataSet, dataset_id)


def test_it_is_published_under_an_identifier_of_the_hubs_own(test_client, published):
    dataset_id, pid = published

    with test_client.application.app_context():
        dataset = _dataset(test_client, dataset_id)
        assert ULID.fullmatch(pid)
        assert dataset.status == DatasetStatus.PUBLISHED.value
        assert (dataset.pid, dataset.pid_scheme, dataset.provider) == (
            pid,
            "local",
            "local_publication",
        )
        assert dataset.publisher_record_id == pid
        # No DOI anywhere: a prefix nobody registered would be a false one.
        assert dataset.ds_meta_data.dataset_doi is None
        assert dataset.ds_meta_data.deposition_id is None
        assert dataset.published_at is not None
        assert dataset.identifier_label() == "ID"


def test_its_landing_is_on_the_hub(test_client, published):
    dataset_id, pid = published

    response = test_client.get(f"/records/{pid}/")

    assert response.status_code == 200
    body = response.data.decode()
    assert "Local models" in body
    assert "This dataset is local" not in body
    with test_client.application.test_request_context("/"):
        assert _dataset(test_client, dataset_id).get_uvlhub_doi() == (
            f"http://localhost/records/{pid}/"
        )
    assert test_client.get(f"/records/{pid}").status_code == 200


def test_its_metadata_names_the_landing_and_no_doi(test_client, published):
    _, pid = published
    landing = f"http://localhost/records/{pid}/"

    json_ld = test_client.get(
        f"/records/{pid}/", headers={"Accept": "application/ld+json"}
    ).get_json()
    datacite = json.loads(
        test_client.get(
            f"/records/{pid}/",
            headers={"Accept": "application/vnd.datacite.datacite+json"},
        ).data
    )["data"]["attributes"]

    assert json_ld["@id"] == landing
    assert {"propertyID": "local", "value": pid, "url": landing}.items() <= (
        json_ld["identifier"][0].items()
    )
    assert "doi.org" not in json.dumps(json_ld)
    assert datacite["doi"] is None
    assert datacite["url"] == landing


def test_what_no_published_dataset_holds_has_no_landing(
    test_client, make_user, make_draft
):
    assert test_client.get("/records/01JBX0K3Q8ZV5N6W2D4H7T9R1C/").status_code == 404
    with test_client.application.app_context():
        draft = make_draft(make_user(), title="Draft")
        draft.pid, draft.pid_scheme = "01JBX0K3Q8ZV5N6W2D4H7T9R1D", "doi"
        db.session.commit()

    # An identifier of another scheme is not this landing's.
    assert test_client.get("/records/01JBX0K3Q8ZV5N6W2D4H7T9R1D/").status_code == 404


def test_a_withdrawn_one_leaves_its_tombstone_there(test_client, published):
    dataset_id, pid = published
    with test_client.application.app_context():
        DataSetService().withdraw(
            _dataset(test_client, dataset_id), "At its authors' request"
        )

    response = test_client.get(
        f"/records/{pid}/", headers={"Accept": "application/json"}
    )

    assert response.status_code == 410
    assert response.get_json()["error"] == "withdrawn"
    assert pid in response.get_json()["citation"]


def test_its_metadata_changes_need_no_sync(test_client, published):
    from werkzeug.datastructures import MultiDict

    dataset_id, _ = published
    with test_client.application.app_context():
        result = DataSetService().update_metadata_from_request(
            _dataset(test_client, dataset_id),
            MultiDict([("title", "Renamed"), ("description", "d")]),
        )
        dataset = _dataset(test_client, dataset_id)
        assert result == {"metadata_synced": True, "sync_deferred": False}
        assert dataset.status == DatasetStatus.PUBLISHED.value
        assert dataset.ds_meta_data.title == "Renamed"


def test_api_v1_publishes_it_with_no_doi_and_its_identifier(
    test_client, make_user, make_draft
):
    from splent_io.splent_feature_apikeys.services import ApiTokenService

    with test_client.application.app_context():
        user = make_user()
        dataset_id = make_draft(user).id
        _row, token = ApiTokenService().mint(user, "test", ["write_dataset"], 30)

    response = test_client.post(
        f"/api/v1/datasets/{dataset_id}/publish",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["doi"] is None
    assert body["pid_scheme"] == "local"
    assert ULID.fullmatch(body["pid"])
    assert body["landing_url"].endswith(f"/records/{body['pid']}/")
    assert re.search(r"/hubfiles/raw/\d+/model\.uvl$", body["files"][0]["raw_url"])


def test_a_new_version_gets_an_identifier_of_its_own(test_client, published, make_user):
    import io

    from werkzeug.datastructures import FileStorage

    dataset_id, pid = published
    with test_client.application.app_context():
        origin = _dataset(test_client, dataset_id)
        version = DataSetService().create_new_version(
            origin,
            FileStorage(stream=io.BytesIO(b"features\n    Two\n"), filename="v2.uvl"),
            origin.user,
        )
        assert version.is_published()
        assert version.pid_scheme == "local"
        assert version.pid != pid
        assert version.dataset_version == 2
        assert [v.pid for v in origin.all_versions()] == [pid, version.pid]


def test_the_reconciliation_lets_go_of_a_record_that_never_went_public(
    test_client, make_user, make_draft
):
    from splent_io.splent_feature_dataset.publishing import PublishDataset

    with test_client.application.app_context():
        draft = make_draft(make_user())
        draft.status = DatasetStatus.FAILED.value
        draft.provider = "local_publication"
        draft.publisher_record_id = "01JBX0K3Q8ZV5N6W2D4H7T9R1E"
        db.session.commit()

        report = PublishDataset().reconcile()

        assert [entry["dataset_id"] for entry in report["released"]] == [draft.id]
        assert _dataset(test_client, draft.id).publisher_record_id is None


def test_my_datasets_lists_it_with_the_published_ones(test_client, published, login):
    dataset_id, pid = published
    login()

    body = test_client.get("/datasets/list").data.decode()

    published_table = body[body.index('id="synchronizedDatasetsTable"') :].split(
        "</table>"
    )[0]
    assert f"/records/{pid}/" in published_table
