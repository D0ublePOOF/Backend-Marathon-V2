from app.editorial.compatibility import public_issue
from app.editorial.taxonomy import sections


def assemble_edition(rows, section):
    for row in rows:
        if not section or section in sections(row["tags"]):
            yield dict(slug=row["slug"], issue=public_issue(row["version"]), title=row["title"])
