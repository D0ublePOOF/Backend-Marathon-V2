CREATE TABLE IF NOT EXISTS pool_archive (
    tenant TEXT NOT NULL,
    fund TEXT NOT NULL,
    file TEXT NOT NULL,
    edition TEXT NOT NULL,
    ordinal INTEGER NOT NULL CHECK (ordinal >= 1),
    posting TEXT NOT NULL,
    root_notice TEXT NOT NULL,
    request TEXT NOT NULL,
    receipt TEXT NOT NULL,
    PRIMARY KEY (tenant, fund, file, edition),
    UNIQUE (tenant, fund, file, ordinal),
    UNIQUE (tenant, fund, posting),
    FOREIGN KEY (tenant, fund, posting) REFERENCES fund_paper(tenant, fund, notice),
    FOREIGN KEY (tenant, fund, root_notice) REFERENCES fund_paper(tenant, fund, notice)
);
