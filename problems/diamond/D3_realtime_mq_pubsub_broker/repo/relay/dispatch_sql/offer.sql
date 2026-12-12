SELECT version,recipient,deadline FROM dispatch_offer WHERE seq=:seq AND subscriber=:subscriber
    AND generation=:generation AND attempt=:attempt;
