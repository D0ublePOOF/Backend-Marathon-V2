ATTEMPT_LIMIT = 3

def expired(deadline, now):
    return deadline <= now
