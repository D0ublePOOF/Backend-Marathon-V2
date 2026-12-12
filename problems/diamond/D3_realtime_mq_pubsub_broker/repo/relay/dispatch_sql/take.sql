UPDATE queue SET state='leased',owner=:worker,token=:token,until_ms=:until,attempts=attempts+1
 WHERE seq=:seq AND subscriber=:subscriber AND state IN ('ready','leased');
