CREATE TABLE IF NOT EXISTS clearance_claim_pages (
    tenant TEXT NOT NULL, packet TEXT NOT NULL, claim TEXT NOT NULL, edition TEXT NOT NULL,
    PRIMARY KEY(tenant,packet,claim,edition),
    FOREIGN KEY(tenant,packet) REFERENCES clearance_packets(tenant,packet)
);

CREATE TABLE IF NOT EXISTS clearance_claim_archive (
    tenant TEXT NOT NULL, packet TEXT NOT NULL, pages TEXT NOT NULL,
    PRIMARY KEY(tenant,packet),
    FOREIGN KEY(tenant,packet) REFERENCES clearance_packets(tenant,packet)
);

CREATE TABLE IF NOT EXISTS clearance_pool_slip (
    tenant TEXT NOT NULL, packet TEXT NOT NULL, fund TEXT NOT NULL, file TEXT NOT NULL,
    edition TEXT NOT NULL, as_of_day INTEGER NOT NULL,
    PRIMARY KEY(tenant,packet,fund,file,edition),
    FOREIGN KEY(tenant,packet) REFERENCES clearance_packets(tenant,packet)
);

CREATE TABLE IF NOT EXISTS clearance_pool_print (
    tenant TEXT NOT NULL, packet TEXT NOT NULL, fund TEXT NOT NULL, file TEXT NOT NULL, edition TEXT NOT NULL,
    page TEXT NOT NULL, PRIMARY KEY(tenant,packet,fund,file,edition),
    FOREIGN KEY(tenant,packet,fund,file,edition) REFERENCES clearance_pool_slip(tenant,packet,fund,file,edition)
);
