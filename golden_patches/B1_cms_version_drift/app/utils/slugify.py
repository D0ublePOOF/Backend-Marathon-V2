import re
from app.editorial.slug_identity import candidate


def make_base_slug(title: str) -> str:
    text = (title or "").strip().lower()
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", text).strip("-") or "untitled"


def allocate_unique_slug(db, title, exclude_article_id=None):
    base = make_base_slug(title)
    ordinal = 1
    slug = candidate(base, ordinal)
    while db.execute("SELECT 1 FROM articles WHERE slug=? AND id IS NOT ?",
                     (slug, exclude_article_id)).fetchone():
        ordinal += 1
        slug = candidate(base, ordinal)
    return slug
