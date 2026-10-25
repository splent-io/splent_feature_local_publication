from splent_framework.blueprints.base_blueprint import create_blueprint

from splent_io.splent_feature_dataset.publication import register_deposition_provider
from splent_io.splent_feature_local_publication.services import (
    LocalPublicationProvider,
)

local_publication_bp = create_blueprint(__name__)


def init_feature(app):
    # A publication provider of the dataset feature (its publication.py),
    # next to zenodo: a dataset published through it gets an identifier of
    # the hub's own, its public id, and dataset's /records/<public_id>/ is
    # its landing (services.py).
    register_deposition_provider(app, LocalPublicationProvider)


def inject_context_vars(app):
    return {}
