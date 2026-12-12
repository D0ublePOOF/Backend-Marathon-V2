from ..clearance.read import read


def frozen(db, tenant, packet):
    source = read(db,tenant,packet)
    return source, {name:int(amount) for name,amount in source['stock'].items()}
