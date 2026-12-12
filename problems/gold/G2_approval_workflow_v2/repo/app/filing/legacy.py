from app.filing.card_checksum import old_attachment_receipt


def receipt(ticket):
    names = [row["filename"] for row in ticket["attachments"]]
    return old_attachment_receipt(names)
