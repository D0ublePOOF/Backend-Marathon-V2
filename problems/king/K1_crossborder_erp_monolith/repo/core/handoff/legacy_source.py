from .queries import statement


def live(db,tenant):
    stock = dict(statement(db,'current_stock',tenant))
    returns = statement(db,'return_counts',tenant).fetchone()[0]
    return {'stock':stock,'returns':returns}
