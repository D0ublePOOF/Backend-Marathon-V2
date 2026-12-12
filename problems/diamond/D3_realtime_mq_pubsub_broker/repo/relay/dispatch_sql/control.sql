SELECT version FROM dispatch_control WHERE seq=:seq AND subscriber=:subscriber
    AND generation=:generation AND attempt=:attempt;
