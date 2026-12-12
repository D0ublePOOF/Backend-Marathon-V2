from invoices import cancel, issue


def reopen(db, data, account):
    status, result = cancel(db, data, account["plan"])
    if status != 200:
        return status, result
    return issue(db, {**data, "id": data["replacement"]})
