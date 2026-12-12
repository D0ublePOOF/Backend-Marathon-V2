UPDATE queue SET owner=:owner,token=:token,until_ms=:deadline
WHERE seq=:seq AND subscriber=:subscriber AND state='leased';
