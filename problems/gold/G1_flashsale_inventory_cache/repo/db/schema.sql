CREATE TABLE IF NOT EXISTS inventory (
    sku TEXT PRIMARY KEY,
    total_stock INTEGER NOT NULL,
    available INTEGER NOT NULL,
    reserved INTEGER NOT NULL DEFAULT 0,
    sold INTEGER NOT NULL DEFAULT 0,
    revision INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS reservations (
    reservation_id TEXT PRIMARY KEY,
    sku TEXT NOT NULL REFERENCES inventory(sku),
    user_id TEXT NOT NULL,
    receipt TEXT NOT NULL,
    qty INTEGER NOT NULL,
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    UNIQUE(user_id, receipt)
);
CREATE INDEX IF NOT EXISTS reservation_window ON reservations(status, expires_at);
CREATE INDEX IF NOT EXISTS reservation_by_sku ON reservations(sku, created_at);

CREATE TABLE IF NOT EXISTS handover_log (
    sku TEXT NOT NULL REFERENCES inventory(sku),
    sheet TEXT NOT NULL,
    instructions TEXT NOT NULL,
    confirmation TEXT NOT NULL,
    PRIMARY KEY (sku, sheet)
);
