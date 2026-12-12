INSERT INTO dispatch_policy(lane,subscriber,edition,schedule) VALUES (:lane,:subscriber,:edition,:schedule)
    ON CONFLICT(lane,subscriber) DO UPDATE SET edition=excluded.edition,schedule=excluded.schedule;
