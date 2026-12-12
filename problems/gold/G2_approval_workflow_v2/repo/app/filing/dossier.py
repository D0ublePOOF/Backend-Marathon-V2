from app.filing.legacy import receipt
from app.filing.projection import material
from app.filing.render import document


def dossier(body):
    packet = material(body)
    return document(packet, receipt(body["ticket"]))
