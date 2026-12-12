from .atoms import Slip
from .origins import shipment
from .stock import transfers, view
from .values import score


def plan(db, engine, tenant, operations):
    stock = view(db, tenant)
    for reference, destination, rate in operations:
        returned, received = shipment(db, tenant, reference, destination)
        movements = transfers(received, returned["units"], destination, stock)
        yield Slip(reference, destination, rate, returned["units"], score(engine, returned["amount"], rate), movements)
