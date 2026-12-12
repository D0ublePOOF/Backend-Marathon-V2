UPDATE queue
SET state=:state, owner=NULL, token=NULL, until_ms=0
WHERE seq=:seq AND subscriber=:subscriber AND state='leased'
  AND token=:token AND generation=:generation AND attempts=:attempt
  AND until_ms=:until AND until_ms<=:now
