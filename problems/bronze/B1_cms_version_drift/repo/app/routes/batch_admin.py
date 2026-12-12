from __future__ import annotations

from flask import Blueprint, jsonify, request
from app.db import get_db
from app.editorial.press_packet import story_ids
from app.services.publishing import batch_publish_articles

bp = Blueprint("batch_admin", __name__, url_prefix="/api/admin")


@bp.post("/batch-publish")
def batch_publish():
    try:
        ids = story_ids(request.get_json(silent=True), "article_ids")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    result = batch_publish_articles(get_db(), ids)
    return jsonify(result)
