from app.legacy_compat import serialize_article
from app.services.lookup import current_articles


def matching_articles(db, status, tag):
    matches = []
    for row in current_articles(db, status):
        article = serialize_article(row)
        if not tag or tag in article["tags"]:
            matches.append(article)
    return {"articles": matches, "total": len(matches)}
