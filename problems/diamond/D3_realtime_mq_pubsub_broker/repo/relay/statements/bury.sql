UPDATE queue SET state='dead',owner=NULL,token=NULL,until_ms=0 WHERE seq=? AND subscriber=?
