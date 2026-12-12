from app.filing.form_projection import form_view

EXPORTS = {"form": form_view}


def for_export(item, value):
    encoder = EXPORTS.get(item)
    return encoder(value) if encoder is not None else value
