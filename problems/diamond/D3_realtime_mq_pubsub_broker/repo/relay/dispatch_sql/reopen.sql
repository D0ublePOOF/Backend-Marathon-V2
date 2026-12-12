UPDATE queue SET state='ready',generation=generation+1,attempts=0,owner=NULL,token=NULL,until_ms=0
    WHERE seq=:seq AND subscriber=:subscriber AND state='dead';
