UPDATE queue SET state='leased',owner=?,token=?,until_ms=?,attempts=?
WHERE seq=? AND subscriber=?
