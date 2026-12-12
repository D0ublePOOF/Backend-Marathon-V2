SELECT a.event,e.key,a.generation,a.attempt,a.event_kind AS kind,a.worker,a.clock AS now,a.available AS due
    FROM dispatch_lifecycle a JOIN envelopes e ON e.seq=a.seq
    WHERE a.lane=:lane AND a.subscriber=:subscriber AND a.event>:after AND (:key IS NULL OR e.key=:key)
    ORDER BY a.event LIMIT :count;
