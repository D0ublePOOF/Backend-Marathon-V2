from app.legacy_compat import utc_now
from app.editorial.audit_context import release_context
from app.editorial.copy_gate import has_headline
from app.editorial.queue_order import ordered_unique
from app.editorial.revision_event import release_status
from app.editorial.revision_snapshot import snapshot_values
from app.services.edition import release_number
from app.services.versioning import record_revision


class PublishValidationError(ValueError):
    pass


def publish_single_article(db, row):
    if row["status"] == "published":
        return row
    if not has_headline(row["title"]):
        raise PublishValidationError("incomplete_copy")
    version = release_number(row["version"])
    context = release_context(row, version)
    db.execute(
        "UPDATE articles SET status='published', locked=1, version=?, updated_at=? WHERE id=?",
        (context["to_version"], utc_now(), context["article_id"]),
    )
    record_revision(db, **snapshot_values(row, version, release_status(row["status"])))
    db.commit()
    return db.execute("SELECT * FROM articles WHERE id=?", (row["id"],)).fetchone()


def batch_publish_articles(db, article_ids):
    published, skipped = [], []
    for aid in ordered_unique(article_ids):
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM articles WHERE id=?", (aid,)).fetchone()
        if row is None:
            skipped.append({"id": aid, "reason": "not_found"})
            db.rollback()
            continue
        try:
            publish_single_article(db, row)
            db.commit()
            published.append(aid)
        except PublishValidationError as exc:
            db.rollback()
            skipped.append({"id": aid, "reason": str(exc)})
    return {"published": published, "skipped": skipped}

def approval_error(packet, row):
    if "approved_version" not in packet:
        return None
    value = packet["approved_version"]
    if not isinstance(value, int):
        return {"error": "invalid_approval"}, 400
    if value > row["version"]:
        return {"error": "stale_approval", "current_version": row["version"]}, 409
    return None
