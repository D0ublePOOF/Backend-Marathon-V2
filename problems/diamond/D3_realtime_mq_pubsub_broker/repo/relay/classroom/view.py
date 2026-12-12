import json


def leased(row, token, until):
    return {"key": row["key"], "topic": row["topic"], "body": json.loads(row["payload"]),
            "color": row["color"], "receipt": token, "until": until, "attempt": row["attempts"] + 1,
            "generation": row["generation"]}


def state(row):
    return {"state": row["state"], "color": row["color"], "due": row["due"],
            "attempt": row["attempts"], "generation": row["generation"]}
