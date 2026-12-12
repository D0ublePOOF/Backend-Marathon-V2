def reply(row, token, until, version, **extra):
    return {"key": row["key"], "receipt": token, "until": until,
            "generation": row["generation"], "attempt": row["attempts"], "version": version, **extra}
