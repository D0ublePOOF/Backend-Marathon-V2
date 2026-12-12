from app.press.archive_view import assemble_edition
from app.services.lookup import current_articles


def edition_feed(db, section):
    return list(assemble_edition(current_articles(db, "published"), section.strip() if section else None))
