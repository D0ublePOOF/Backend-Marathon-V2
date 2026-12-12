SELECT e.key,e.topic,e.payload,q.* FROM envelopes e JOIN queue q USING(seq)
WHERE e.lane=? AND e.key=? AND q.subscriber=?
