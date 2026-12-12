import re
from app.editorial.slug_identity import candidate as print_slug


def make_base_slug(title: str) -> str:
    text = (title or "").strip().lower()
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", text).strip("-") or "untitled"


def allocate_unique_slug(db, title, exclude_article_id=None):
    base = make_base_slug(title)
    candidate = print_slug(base, 1)
    ordinal = 1
    while db.execute("SELECT 1 FROM articles WHERE slug=? AND id IS NOT ?",
                     (candidate, exclude_article_id)).fetchone():
        candidate = f"{base}-{ordinal}"
        ordinal += 1
    return candidate
