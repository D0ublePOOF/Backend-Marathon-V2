SELECT worker,generation,attempt,disposition,delay,result FROM dispatch_receipt
    WHERE seq=:seq AND subscriber=:subscriber AND token=:token;
