from flask import abort
from splent_framework.services.service_locator import service_proxy

from splent_io.splent_feature_local_publication import local_publication_bp
from splent_io.splent_feature_local_publication.services import SCHEME

dataset_service = service_proxy("DataSetService")


@local_publication_bp.route("/records/<string:pid>", methods=["GET"])
@local_publication_bp.route("/records/<string:pid>/", methods=["GET"])
def record(pid):
    """The landing of a dataset published on the hub (F5-6): the page, the
    FAIR metadata by content negotiation and the tombstone of a withdrawn
    one, as dataset answers them at /doi/<doi>/ (landing_response). An
    identifier no published dataset holds is a 404, a draft's included."""
    from splent_io.splent_feature_dataset.routes import landing_response

    dataset = dataset_service.find_by_pid(pid, SCHEME)
    if dataset is None:
        abort(404)
    return landing_response(dataset)
