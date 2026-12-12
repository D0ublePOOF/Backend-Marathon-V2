from sqlite3 import Connection, Row

from app.legacy_compat import utc_now
from app.editorial.audit_context import release_context
from app.services.edition import release_number
from app.services.versioning import record_revision
from app.editorial.copy_gate import is_publishable
from app.editorial.revision_event import release_status
from app.editorial.revision_snapshot import snapshot_values
from app.editorial.queue_order import ordered_unique


class PublishValidationError(ValueError):
    pass


def publish_single_article(db: Connection, row: Row) -> Row:
    if row["status"] == "published":
        return row
    if not is_publishable(row["title"], row["body"]):
        raise PublishValidationError("incomplete_copy")
    version = release_number(row["version"])
    status = release_status(row["status"])
    release = release_context(row, version)
    try:
        update = db.execute(
            """UPDATE articles SET status=?, locked=1, version=?, updated_at=?
               WHERE id=? AND version=? AND status='draft'""",
            (status, release["to_version"], utc_now(), release["article_id"], release["from_version"]),
        )
        if update.rowcount != 1:
            raise PublishValidationError("stale_copy")
        record_revision(db, **snapshot_values(row, version, status))
        updated = db.execute("SELECT * FROM articles WHERE id=?", (release["article_id"],)).fetchone()
        db.commit()
        return updated
    except Exception:
        db.rollback()
        raise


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
    if type(value) is not int or value < 1:
        return {"error": "invalid_approval"}, 400
    if value != row["version"]:
        return {"error": "stale_approval", "current_version": row["version"]}, 409
    return None
