UPDATE queue SET owner=:owner,token=:token,until_ms=:deadline
 WHERE seq=:seq AND subscriber=:subscriber
   AND state='leased' AND token=:observed_token AND owner=:observed_owner
   AND generation=:generation AND attempts=:attempt AND until_ms>:at;
