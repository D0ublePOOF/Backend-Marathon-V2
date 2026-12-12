from app.filing.projection import material
from app.filing.reconcile import validate
from app.filing.render import document
from app.filing.signature import receipt


def dossier(body):
    packet = material(body)
    if packet.get("format") != "archive-v2":
        raise ValueError("Dossier printer loaded a stale edition")
    validate(packet)
    certificate = receipt(packet)
    return document(packet, certificate)
