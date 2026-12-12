import unicodedata


def normalize_text(raw):
    return unicodedata.normalize("NFC", raw)
