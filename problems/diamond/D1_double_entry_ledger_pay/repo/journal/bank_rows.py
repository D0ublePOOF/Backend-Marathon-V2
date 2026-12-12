from amounts import cents


def rows_from(command):
    return list({raw["account"]: cents(raw["balance"]) for raw in command["rows"]}.items())
