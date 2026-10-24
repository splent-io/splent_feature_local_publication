from flask import render_template
from splent_io.splent_feature_local_publication import local_publication_bp


@local_publication_bp.route("/local_publication", methods=["GET"])
def index():
    return render_template("local_publication/index.html")
