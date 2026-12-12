from app.legacy_compat import utc_now
from app.services.lookup import find_article
from app.services.versioning import next_version_for_update, record_revision


def withdraw(db, row):
    aid = row["id"]
    version = next_version_for_update(row["version"])
    db.execute(
        "UPDATE articles SET status='draft', locked=0, version=?, updated_at=? WHERE id=?",
        (version, utc_now(), aid),
    )
    record_revision(db, article_id=aid, version=version,
                    title=row["title"], body=row["body"], status="draft")
    db.commit()
    return find_article(db, "id", aid)
