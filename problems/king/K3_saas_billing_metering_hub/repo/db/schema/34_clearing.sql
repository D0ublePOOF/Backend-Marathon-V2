CREATE TABLE IF NOT EXISTS clearing_moves (
    tenant TEXT NOT NULL,
    transfer TEXT NOT NULL,
    from_book TEXT NOT NULL,
    to_book TEXT NOT NULL,
    intent TEXT NOT NULL,
    receipt TEXT NOT NULL,
    PRIMARY KEY (tenant, transfer)
);
CREATE INDEX IF NOT EXISTS clearing_origin ON clearing_moves (tenant, from_book);
CREATE INDEX IF NOT EXISTS clearing_destination ON clearing_moves (tenant, to_book);
