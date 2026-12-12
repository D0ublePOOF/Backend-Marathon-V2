from billing_sql import statement

SELECT = statement('seals','select')
APPEND = statement('seals','append')


def read(db, tenant, ident):
    return db.execute(SELECT, (tenant,ident)).fetchone()


def save(db, tenant, period, ident, signature, payload):
    db.execute(APPEND, (tenant,period,ident,signature,payload))
