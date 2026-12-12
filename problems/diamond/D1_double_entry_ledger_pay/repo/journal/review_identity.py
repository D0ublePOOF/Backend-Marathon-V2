from certificate_seal import seal


def evidence_id(command, choices):
    return seal([command["review"], command["revision"], command["comment"], sorted(choices)])
