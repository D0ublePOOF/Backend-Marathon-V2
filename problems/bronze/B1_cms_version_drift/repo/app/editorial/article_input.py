from collections.abc import Mapping

from app.editorial.tag_storage import encode_tags


class MalformedCopy(ValueError):
    pass


def draft_fields(payload, article=None):
    if not isinstance(payload, Mapping):
        raise MalformedCopy("invalid_article")
    prior = article or dict(title="", body="", tags="", author="anonymous")
    headline = str(payload.get("title", prior["title"]) or "").strip()
    if not headline:
        raise MalformedCopy("title_required")
    tags = encode_tags(payload["tags"]) if "tags" in payload else prior["tags"]
    return headline, str(payload.get("body", prior["body"]) or ""), tags
