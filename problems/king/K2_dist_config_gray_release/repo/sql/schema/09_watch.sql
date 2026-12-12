CREATE TABLE IF NOT EXISTS watch_notice(
    tenant TEXT NOT NULL, serial INTEGER NOT NULL, note TEXT NOT NULL, revision INTEGER NOT NULL,
    room TEXT NOT NULL, start INTEGER NOT NULL, finish INTEGER NOT NULL, loss INTEGER NOT NULL,
    PRIMARY KEY(tenant,serial), UNIQUE(tenant,note,revision)
);
CREATE TABLE IF NOT EXISTS watch_original(
    tenant TEXT NOT NULL, book TEXT NOT NULL, packet TEXT NOT NULL, selected TEXT NOT NULL, capacity TEXT NOT NULL,
    PRIMARY KEY(tenant,book)
);
CREATE TABLE IF NOT EXISTS watch_edition(
    tenant TEXT NOT NULL, book TEXT NOT NULL, edition INTEGER NOT NULL, sheet TEXT NOT NULL,
    PRIMARY KEY(tenant,book,edition)
);
CREATE TABLE IF NOT EXISTS watch_exchange(
    tenant TEXT NOT NULL, book TEXT NOT NULL, request TEXT NOT NULL, moves TEXT NOT NULL, sheet TEXT NOT NULL,
    PRIMARY KEY(tenant,book,request)
);
