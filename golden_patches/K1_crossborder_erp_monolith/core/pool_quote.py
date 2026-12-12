"""Look up the signed editions and price their pool against the common evidence."""
from . import claim_forms, claim_sources, pool_manifest, pool_settlement
from .claim_witnesses import feasible_vectors
from .errors import DomainError
from .origin_trace import label, number, shape, visible


def validate(members, cut):
    if not isinstance(members, list) or not 1 <= len(members) <= 6:
        raise DomainError("pool_invalid", 422)
    try:
        shape(cut, ("origin", "cost", "bank"))
        for value in cut.values():
            number(value, 0, 2**53 - 1)
        claims = set()
        for member in members:
            shape(member, ("claim", "version", "weight"))
            claims.add(label(member["claim"]))
            number(member["version"], 0, 2**53 - 1)
            number(member["weight"], 1, 1_000_000)
    except DomainError as error:
        raise DomainError("pool_invalid", 422) from error
    if len(claims) != len(members):
        raise DomainError("pool_invalid", 422)


def assert_current(db, tenant, members, cut):
    validate(members, cut)
    forms = [claim_forms.fetch(db, tenant, member["claim"]) for member in members]
    if any(form["version"] != member["version"] for member, form in zip(members, forms)):
        raise DomainError("pool_stale")
    common = pool_manifest.common_form(forms)
    if claim_sources.current_cut(db, tenant, common) != cut:
        raise DomainError("pool_stale")


def quote(db, engine, tenant, members, cut):
    validate(members, cut)
    forms = [claim_forms.fetch(db, tenant, m["claim"], m["version"]) for m in members]
    common = pool_manifest.common_form(forms)
    lots, owners, policies = pool_manifest.assemble(members, forms)
    head = claim_sources.current_cut(db, tenant, common)
    if any(cut[name] > latest for name, latest in head.items()):
        raise DomainError("recall_cut")
    origin = visible(db, tenant, common["book"], cut["origin"], common["through"])
    terms = claim_sources.purchase_terms(db, tenant, cut["cost"], lots)
    faces = claim_sources.paid_faces(db, tenant, common["statement"], cut["bank"])
    vectors = feasible_vectors(origin, lots)
    return {"cut": cut, **pool_settlement.price(terms, owners, policies, faces, vectors)}
