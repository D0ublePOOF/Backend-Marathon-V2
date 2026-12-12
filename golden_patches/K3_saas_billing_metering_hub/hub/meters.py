from datetime import datetime, timezone

from meter_projection import adjustments
from cycle_state import advance, freeze

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def clock(text):
    if not isinstance(text, str):
        raise ValueError("meter timestamp")
    try:
        moment = datetime.fromisoformat(text)
        if moment.utcoffset() is None or moment.microsecond:
            raise ValueError("offset and whole second required")
        utc = moment.astimezone(timezone.utc)
        if utc.microsecond:
            raise ValueError("whole UTC second required")
        elapsed = utc - EPOCH
    except OverflowError as error:
        raise ValueError("meter timestamp out of range") from error
    return elapsed.days * 86400 + elapsed.seconds, f"{utc.year:04d}-{utc.month:02d}"


def record(db, data):
    tenant, meter, ticket = data["tenant"], data["meter"], data["ticket"]
    if not all(isinstance(field, str) and field for field in (tenant, meter, ticket)):
        raise ValueError("meter identifiers")
    value = data["value"]
    if type(value) is not int or not 0 <= value < 10_000:
        raise ValueError("meter value")
    instant, period = clock(data["at"])
    account = db.execute("SELECT plan FROM account WHERE tenant=?", (tenant,)).fetchone()
    if account is None:
        return 404, {"error": "tenant"}

    receipt = db.execute("SELECT meter,instant,value FROM meter_receipt WHERE tenant=? AND ticket=?",
                         (tenant, ticket)).fetchone()
    confirmation = {"ticket": ticket, "meter": meter}
    if receipt is not None:
        if tuple(receipt) == (meter, instant, value):
            return 200, confirmation
        return 409, {"error": "reading_conflict"}

    deltas = adjustments(db, tenant, meter, instant, period, value)
    for month, delta in deltas.items():
        if delta and db.execute("SELECT 1 FROM invoice WHERE tenant=? AND period=? AND voided=0",
                                (tenant, month)).fetchone():
            return 409, {"error": "closed"}

    db.execute("INSERT INTO meter_receipt VALUES(?,?,?,?,?)", (tenant, ticket, meter, instant, value))
    db.execute("INSERT INTO meter_reading VALUES(?,?,?,?,?) ON CONFLICT(tenant,meter,instant) "
               "DO UPDATE SET value=excluded.value", (tenant, meter, instant, period, value))
    for month, delta in deltas.items():
        if delta:
            freeze(db, tenant, month, account["plan"])
            db.execute("INSERT INTO meter_rollup VALUES(?,?,?) ON CONFLICT(tenant,period) "
                       "DO UPDATE SET units=meter_rollup.units+excluded.units", (tenant, month, delta))
    for month in deltas:
        advance(db, tenant, month)
    return 201, confirmation
