CREATE TABLE IF NOT EXISTS trust_book(
    tenant TEXT NOT NULL, book TEXT NOT NULL, terms TEXT NOT NULL,
    PRIMARY KEY(tenant,book)
);
CREATE TABLE IF NOT EXISTS trust_pledge(
    tenant TEXT NOT NULL, invoice TEXT NOT NULL, book TEXT NOT NULL,
    PRIMARY KEY(tenant,invoice)
);
CREATE TABLE IF NOT EXISTS trust_events(
    tenant TEXT NOT NULL, book TEXT NOT NULL, serial INTEGER NOT NULL,
    ticket TEXT NOT NULL, intent TEXT NOT NULL, receipt TEXT NOT NULL,
    PRIMARY KEY(tenant,book,serial), UNIQUE(tenant,book,ticket)
);
