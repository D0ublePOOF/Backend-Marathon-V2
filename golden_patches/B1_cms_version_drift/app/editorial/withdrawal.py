from app.legacy_compat import utc_now
from app.services.lookup import find_article
from app.services.versioning import next_version_for_update, record_revision


def withdraw(db, row):
    if row["status"] == "draft":
        return row
    aid = row["id"]
    version = next_version_for_update(row["version"])
    try:
        updated = db.execute(
            "UPDATE articles SET status='draft', locked=0, version=?, updated_at=? "
            "WHERE id=? AND version=? AND status='published'",
            (version, utc_now(), aid, row["version"]),
        )
        if updated.rowcount != 1:
            raise RuntimeError("stale_print_edition")
        record_revision(db, article_id=aid, version=version,
                        title=row["title"], body=row["body"], status="draft")
        article = find_article(db, "id", aid)
        db.commit()
        return article
    except Exception:
        db.rollback()
        raise
