INSERT INTO dispatch_control(seq,subscriber,generation,attempt,version)
    VALUES(:seq,:subscriber,:generation,:attempt,:version)
    ON CONFLICT(seq,subscriber) DO UPDATE SET generation=excluded.generation,
        attempt=excluded.attempt,version=excluded.version;
