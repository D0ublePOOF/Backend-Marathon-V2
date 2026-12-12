UPDATE queue SET state=:state,owner=NULL,token=NULL,until_ms=0
 WHERE seq=:seq AND subscriber=:subscriber AND state='leased' AND owner=:worker;
