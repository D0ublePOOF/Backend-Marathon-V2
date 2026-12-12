def is_publishable(title: str, body: str) -> bool:
    return bool(title and title.strip() and body and body.strip())


def has_headline(title: str) -> bool:
    return bool(title and title.strip())

