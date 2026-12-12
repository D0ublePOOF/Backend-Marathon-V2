SELECT a.event,e.key,a.generation,a.attempt,a.kind,a.actor,a.at,a.detail
    FROM dispatch_event a JOIN envelopes e ON e.seq=a.seq
    WHERE a.lane=:lane AND a.subscriber=:subscriber AND a.event>:after AND (:key IS NULL OR e.key=:key)
    ORDER BY a.event LIMIT :count;
