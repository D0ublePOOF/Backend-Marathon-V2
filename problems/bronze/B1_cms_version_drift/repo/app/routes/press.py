from flask import Blueprint, jsonify, request

from app.db import get_db
from app.editorial.press_packet import story_ids
from app.press.edition_feed import edition_feed
from app.services.publishing import batch_publish_articles

bp = Blueprint("press", __name__, url_prefix="/press/v1")


@bp.get("/edition")
def current_edition():
    return jsonify(edition_feed(get_db(), request.args.get("section")))


@bp.post("/handover")
def handover():
    try:
        stories = story_ids(request.get_json(), "stories")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    result = batch_publish_articles(get_db(), stories)
    return jsonify(accepted=result["published"], held=result["skipped"])

@bp.get("/copy/<int:story>/<int:version>")
def printed_copy(story, version):
    row = get_db().execute(
        "SELECT * FROM articles WHERE id = ?", (story,)
    ).fetchone()
    if row is None:
        return jsonify(error="no_copy"), 404
    if row["status"] != "published":
        return jsonify(error="not_printed"), 409
    return jsonify(story=story, version=row["version"], title=row["title"], body=row["body"])
