import json
from register_channel import Register
from pathlib import Path


def current_plan(code):
    if not code.isalnum():
        raise ValueError("plan")
    path = Path("plans", code + ".json")
    if not path.is_file():
        raise ValueError("plan")
    return json.loads(path.read_text("utf-8"))


REGISTER = Register()


def read_register(frame):
    return REGISTER.call(frame)


def price(code, units):
    plan = current_plan(code)
    values = [units, *plan["ceilings"], *plan["rates"]]
    return read_register(" ".join(map(str, values)) + "\n")
