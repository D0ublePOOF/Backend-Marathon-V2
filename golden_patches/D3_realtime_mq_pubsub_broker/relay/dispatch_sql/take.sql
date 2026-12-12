UPDATE queue SET state='leased',owner=:worker,token=:token,until_ms=:until,attempts=attempts+1
 WHERE seq=:seq AND subscriber=:subscriber AND attempts=:prior_attempt
   AND generation=:generation
   AND (state='ready' OR (state='leased' AND until_ms<=:now));
