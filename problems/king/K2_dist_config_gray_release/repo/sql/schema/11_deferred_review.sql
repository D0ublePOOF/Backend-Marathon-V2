CREATE TABLE IF NOT EXISTS review_schedule (
    tenant TEXT NOT NULL, request TEXT NOT NULL, review TEXT NOT NULL,
    stamp TEXT NOT NULL, due INTEGER NOT NULL, state TEXT NOT NULL,
    lease_epoch INTEGER NOT NULL DEFAULT 0, owner TEXT, deadline INTEGER, lease TEXT,
    plan TEXT,
    PRIMARY KEY(tenant,request), FOREIGN KEY(tenant,review) REFERENCES impact_review(tenant,request),
    CHECK(state IN ('waiting','leased','complete')),
    CHECK(lease_epoch >= 0)
);
CREATE TABLE IF NOT EXISTS review_delivery (
    tenant TEXT NOT NULL, request TEXT NOT NULL, message TEXT NOT NULL,
    action TEXT NOT NULL, input TEXT NOT NULL, output TEXT NOT NULL,
    PRIMARY KEY(tenant,request,message),
    FOREIGN KEY(tenant,request) REFERENCES review_schedule(tenant,request)
);
CREATE TABLE IF NOT EXISTS review_schedule_event (
    tenant TEXT NOT NULL, request TEXT NOT NULL, revision INTEGER NOT NULL,
    type TEXT NOT NULL, observed INTEGER, data TEXT NOT NULL,
    PRIMARY KEY(tenant,request,revision),
    FOREIGN KEY(tenant,request) REFERENCES review_schedule(tenant,request)
);
CREATE INDEX IF NOT EXISTS review_lease_expiry ON review_schedule(tenant,state,deadline,request);
