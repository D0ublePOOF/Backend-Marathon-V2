INSERT INTO dispatch_cursor(lane,subscriber,slot) VALUES (:lane,:subscriber,:slot)
    ON CONFLICT(lane,subscriber) DO UPDATE SET slot=excluded.slot;
