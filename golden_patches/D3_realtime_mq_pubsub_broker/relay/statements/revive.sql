UPDATE queue SET state='ready',attempts=0,generation=generation+1,owner=NULL,token=NULL,until_ms=0
WHERE seq=? AND subscriber=?
