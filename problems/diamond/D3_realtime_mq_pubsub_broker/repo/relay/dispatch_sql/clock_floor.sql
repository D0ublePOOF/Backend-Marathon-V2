SELECT MAX(clock) AS floor FROM (
    SELECT MAX(at) AS clock FROM dispatch_event
    WHERE seq=:seq AND subscriber=:subscriber AND generation=:generation AND attempt=:attempt
    UNION ALL
    SELECT MAX(clock) AS clock FROM dispatch_lifecycle
    WHERE seq=:seq AND subscriber=:subscriber AND generation=:generation AND attempt=:attempt AND event_kind='claimed'
);
