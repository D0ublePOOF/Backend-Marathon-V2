CREATE TABLE IF NOT EXISTS dock_forms (
    sku TEXT NOT NULL REFERENCES inventory(sku),
    bag TEXT NOT NULL,
    document TEXT NOT NULL,
    kind TEXT NOT NULL,
    material TEXT NOT NULL,
    original TEXT NOT NULL,
    PRIMARY KEY(sku, bag, document)
);
CREATE TABLE IF NOT EXISTS dock_allocations (
    sku TEXT NOT NULL,
    bag TEXT NOT NULL,
    carton TEXT NOT NULL,
    shipment TEXT NOT NULL REFERENCES reservations(reservation_id),
    first_piece INTEGER NOT NULL,
    last_piece INTEGER NOT NULL,
    PRIMARY KEY(sku, bag, carton)
);
CREATE INDEX IF NOT EXISTS dock_shipment_range ON dock_allocations(shipment, first_piece, last_piece);
CREATE TABLE IF NOT EXISTS dock_decisions (
    sku TEXT NOT NULL,
    bag TEXT NOT NULL,
    ticket TEXT NOT NULL,
    carton TEXT NOT NULL,
    from_piece INTEGER NOT NULL,
    to_piece INTEGER NOT NULL,
    grade TEXT NOT NULL,
    parent TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS dock_carton_history ON dock_decisions(sku, bag, carton, from_piece);
