CREATE TABLE IF NOT EXISTS meter_receipt (
    tenant TEXT NOT NULL, ticket TEXT NOT NULL, meter TEXT NOT NULL,
    instant INTEGER NOT NULL, value INTEGER NOT NULL CHECK(value BETWEEN 0 AND 9999),
    PRIMARY KEY(tenant,ticket)
);
CREATE TABLE IF NOT EXISTS meter_reading (
    tenant TEXT NOT NULL, meter TEXT NOT NULL, instant INTEGER NOT NULL,
    period TEXT NOT NULL, value INTEGER NOT NULL CHECK(value BETWEEN 0 AND 9999),
    PRIMARY KEY(tenant,meter,instant)
);
CREATE TABLE IF NOT EXISTS meter_rollup (
    tenant TEXT NOT NULL, period TEXT NOT NULL, units INTEGER NOT NULL,
    PRIMARY KEY(tenant,period)
);
