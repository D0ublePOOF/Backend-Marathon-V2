from queries import load

statements = load("dispatch_sql")
COLORS = ("red", "amber", "green")
ATTEMPTS = 3


def scope(command):
    return {"lane": command["lane"], "subscriber": command["group"]}
