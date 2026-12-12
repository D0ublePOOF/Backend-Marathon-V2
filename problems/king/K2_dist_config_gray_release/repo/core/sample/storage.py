import json
from .sql import query


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def find(db, tenant, ticket):
    return query(db, "written", tenant=tenant, ticket=ticket).fetchone()


def reserve(db, tenant, ticket, target, next_weight, identity, packet, witness):
    query(db, "create", tenant=tenant, ticket=ticket, target=target, next_weight=next_weight,
          identity=identity, packet=encode(packet), witness=witness)


def prior(db, tenant, request):
    return query(db, "approval", tenant=tenant, request=request).fetchone()


def approved(db, tenant, ticket):
    return query(db, "approved_ticket", tenant=tenant, ticket=ticket).fetchone()


def complete(db, tenant, ticket, request, identity, reply):
    query(db, "commit", tenant=tenant, ticket=ticket, request=request, identity=identity, reply=encode(reply))


def projection(db, tenant, ticket):
    return query(db, "projection", tenant=tenant, ticket=ticket).fetchone()


def store_index(db, tenant, ticket, witness, entries, rebuilds):
    query(db, "replace", tenant=tenant, ticket=ticket, stamp=witness, entries=encode(entries), rebuilds=rebuilds)
