import os

import pytest

from splent_framework.fixtures.fixtures import *  # noqa: F401,F403

PASSWORD = "secret-123456"


@pytest.fixture(autouse=True)
def a_hub_of_its_own(tmp_path, monkeypatch, test_app):
    """Every test keeps its files under tmp_path, takes a file of any kind
    (hubfile's generic type: this hub has no file type of its own) and
    publishes on the hub, whatever other provider the app has."""
    monkeypatch.setenv("PROTECTED_UPLOADS_DIR", str(tmp_path / "protected"))
    monkeypatch.setenv("UPLOADS_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))
    config = test_app.config
    monkeypatch.setitem(config, "HUBFILE_STORAGE_ROOT", str(tmp_path / "hubfile"))
    monkeypatch.setitem(config, "HUBFILE_FILE_EXTENSIONS", ["*"])
    monkeypatch.setitem(config, "DATASET_PUBLICATION_PROVIDER", "local_publication")
    monkeypatch.setitem(config, "APIKEYS_SCOPES", [])
    monkeypatch.setitem(config, "APIKEYS_HEADER_ALIASES", [])


@pytest.fixture
def make_user():
    """An active account (call inside an app context)."""
    from splent_io.splent_feature_auth.repositories import UserRepository

    def _make(email="ada@example.com"):
        return UserRepository().create(email=email, password=PASSWORD, active=True)

    return _make


#: A file of a hub with no type of its own, which hubfile's generic type takes.
READINGS = "station,date,mm\nSVQ,2026-10-01,3.2\nSVQ,2026-10-02,0.0\n"


@pytest.fixture
def make_draft(tmp_path):
    """A draft with one CSV, ready to publish (call inside an app context)."""
    from splent_framework.db import db

    from splent_io.splent_feature_dataset.models import Author, DataSet, DSMetaData
    from splent_io.splent_feature_hubfile.services import HubfileService

    def _make(user, title="Rainfall readings", content=READINGS):
        meta = DSMetaData(title=title, description="Daily rainfall", tags="local")
        db.session.add(meta)
        db.session.flush()
        db.session.add(
            Author(name="Lovelace, Ada", affiliation="Engine", ds_meta_data_id=meta.id)
        )
        dataset = DataSet(user_id=user.id, ds_meta_data_id=meta.id)
        db.session.add(dataset)
        db.session.commit()
        source = tmp_path / "sources" / f"{dataset.id}.csv"
        os.makedirs(source.parent, exist_ok=True)
        source.write_text(content)
        HubfileService().store_file(dataset.id, str(source), name="readings.csv")
        db.session.commit()
        return dataset

    return _make


@pytest.fixture
def login(test_client):
    def _login(email="ada@example.com"):
        test_client.post("/login", data={"email": email, "password": PASSWORD})

    return _login
