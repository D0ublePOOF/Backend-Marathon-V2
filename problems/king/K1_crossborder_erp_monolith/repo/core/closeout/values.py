from ..errors import DomainError


def score(engine, amount, rate):
    value, = engine.call("closeout-score", amount, rate)
    try:
        if str(int(value)) != value:
            raise ValueError()
    except (TypeError, ValueError):
        raise DomainError("closing_engine_reply", 503) from None
    return value
