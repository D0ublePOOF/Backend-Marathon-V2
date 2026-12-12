from . import ordering


def evaluate(engine, plan, weight, subjects):
    salt = plan["salt"].encode("utf-8").hex()
    wire = ",".join(subject.encode("utf-8").hex() for subject in subjects)
    witness, *records = engine.call("sample", plan["generation"], salt, weight, wire)
    outcomes = ordering.parse(records, len(subjects))
    return witness, outcomes
