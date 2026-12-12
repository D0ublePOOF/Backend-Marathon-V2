UPDATE queue SET state=:state,owner=NULL,token=NULL,until_ms=0
 WHERE seq=:seq AND subscriber=:subscriber AND state='leased' AND owner=:worker
   AND token=:token AND attempts=:attempt AND generation=:generation AND until_ms>:now;
