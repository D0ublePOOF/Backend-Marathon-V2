UPDATE queue SET state='ready',generation=generation+1,owner=NULL,token=NULL,until_ms=0
WHERE seq=? AND subscriber=?
