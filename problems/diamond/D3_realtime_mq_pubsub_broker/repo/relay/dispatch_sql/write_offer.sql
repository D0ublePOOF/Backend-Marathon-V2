INSERT INTO dispatch_offer(seq,subscriber,generation,attempt,version,recipient,deadline)
    VALUES(:seq,:subscriber,:generation,:attempt,:version,:recipient,:deadline)
    ON CONFLICT(seq,subscriber) DO UPDATE SET generation=excluded.generation,attempt=excluded.attempt,
        version=excluded.version,recipient=excluded.recipient,deadline=excluded.deadline;
