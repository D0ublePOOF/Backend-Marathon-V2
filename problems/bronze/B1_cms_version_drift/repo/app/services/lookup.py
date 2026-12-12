ARTICLE_KEYS = {"id": "id", "slug": "slug"}


def find_article(db, key, value):
    field = ARTICLE_KEYS[key]
    return db.execute(f"SELECT * FROM articles WHERE {field} = ?", (value,)).fetchone()


def current_articles(db, status=None):
    if status:
        return db.execute("SELECT * FROM articles WHERE status=? ORDER BY id", (status,))
    return db.execute("SELECT * FROM articles ORDER BY id")
