CREATE TABLE IF NOT EXISTS fund_paper (
    tenant TEXT NOT NULL REFERENCES merchants(tenant),
    fund TEXT NOT NULL,
    seq INTEGER NOT NULL CHECK (seq > 0),
    notice TEXT NOT NULL,
    day INTEGER NOT NULL CHECK (day BETWEEN 1 AND 1000000),
    replaces TEXT,
    entry TEXT NOT NULL,
    PRIMARY KEY (tenant, fund, seq),
    UNIQUE (tenant, fund, notice),
    FOREIGN KEY (tenant, fund, replaces) REFERENCES fund_paper(tenant, fund, notice)
);

CREATE INDEX IF NOT EXISTS fund_paper_correction ON fund_paper(tenant, fund, replaces);
