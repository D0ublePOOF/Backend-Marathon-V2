from .params import statements


def note(db, ident, row, kind, clock, due, *, worker=None, attempt=None, generation=None):
    args = {**ident, "seq": row["seq"], "generation": row["generation"] if generation is None else generation,
            "attempt": row["attempts"] if attempt is None else attempt, "kind": kind,
            "worker": worker, "clock": clock, "available": due}
    db.execute(statements["append_lifecycle"], args)
