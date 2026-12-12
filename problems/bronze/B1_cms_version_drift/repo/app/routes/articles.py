from __future__ import annotations

from flask import Blueprint, jsonify, request
from app.db import get_db
from app.editorial.article_input import draft_fields
from app.editorial.copy_label import editor_name
from app.editorial.withdrawal import withdraw
from app.services.lookup import find_article
from app.services.read_filter import matching_articles
from app.legacy_compat import serialize_article, utc_now
from app.services.publishing import PublishValidationError, approval_error, publish_single_article
from app.services.versioning import list_revisions, next_version_for_update, record_revision
from app.utils.slugify import allocate_unique_slug

bp = Blueprint("articles", __name__, url_prefix="/api/articles")


@bp.post("")
def create_article():
    data = request.get_json(silent=True) or {}
    try:
        title, body, tags_str = draft_fields(data)
        author = editor_name(data)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    slug = allocate_unique_slug(db, title)
    now = utc_now()
    cur = db.execute(
        """
        INSERT INTO articles (slug, title, body, tags, status, locked, version, author, created_at, updated_at)
        VALUES (?, ?, ?, ?, 'draft', 0, 1, ?, ?, ?)
        """,
        (slug, title, body, tags_str, author, now, now),
    )
    aid = cur.lastrowid
    record_revision(db, article_id=aid, version=1, title=title, body=body, status="draft")
    db.commit()
    row = db.execute("SELECT * FROM articles WHERE id = ?", (aid,)).fetchone()
    return jsonify(serialize_article(row)), 201


@bp.get("")
def list_articles():
    tag = request.args.get("tag")
    status = request.args.get("status")
    return jsonify(matching_articles(get_db(), status, tag))


@bp.get("/<int:article_id>")
def get_article(article_id: int):
    db = get_db()
    row = find_article(db, "id", article_id)
    if not row:
        return jsonify({"error": "not_found"}), 404
    return jsonify(serialize_article(row))


@bp.get("/by-slug/<slug>")
def get_article_by_slug(slug: str):
    db = get_db()
    row = find_article(db, "slug", slug)
    if not row:
        return jsonify({"error": "not_found"}), 404
    return jsonify(serialize_article(row))


@bp.put("/<int:article_id>")
def update_article(article_id: int):
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    row = find_article(db, "id", article_id)
    if not row:
        return jsonify({"error": "not_found"}), 404
    if row["locked"]:
        return jsonify({"error": "article_locked"}), 409

    data = request.get_json(silent=True) or {}
    try:
        new_title, new_body, tags_str = draft_fields(data, row)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    new_slug = row["slug"] if new_title == row["title"] else allocate_unique_slug(db, new_title, exclude_article_id=article_id)
    new_ver = next_version_for_update(row["version"])
    now = utc_now()
    db.execute(
        """
        UPDATE articles
        SET slug = ?, title = ?, body = ?, tags = ?, version = ?, updated_at = ?
        WHERE id = ?
        """,
        (new_slug, new_title, new_body, tags_str, new_ver, now, article_id),
    )
    record_revision(db, article_id=article_id, version=new_ver, title=new_title, body=new_body, status=row["status"])
    db.commit()
    updated = find_article(db, "id", article_id)
    return jsonify(serialize_article(updated))


@bp.post("/<int:article_id>/publish")
def publish_article(article_id: int):
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    row = find_article(db, "id", article_id)
    if not row:
        return jsonify({"error": "not_found"}), 404
    approval = request.get_json(silent=True)
    if approval is not None and not isinstance(approval, dict):
        return jsonify({"error": "invalid_approval"}), 400
    error = approval_error(approval or {}, row)
    if error:
        payload, status = error
        return jsonify(payload), status
    try:
        updated = publish_single_article(db, row)
    except PublishValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(serialize_article(updated))


@bp.post("/<int:article_id>/unpublish")
def unpublish_article(article_id: int):
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    row = find_article(db, "id", article_id)
    if not row:
        return jsonify({"error": "not_found"}), 404
    return jsonify(serialize_article(withdraw(db, row)))


@bp.get("/<int:article_id>/revisions")
def get_revisions(article_id: int):
    db = get_db()
    row = db.execute("SELECT id FROM articles WHERE id = ?", (article_id,)).fetchone()
    if not row:
        return jsonify({"error": "not_found"}), 404
    return jsonify({"revisions": list_revisions(db, article_id)})
