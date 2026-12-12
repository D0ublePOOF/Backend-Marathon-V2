SELECT e.key,e.topic,e.payload,q.* FROM envelopes e JOIN queue q USING(seq)
WHERE NOT EXISTS (SELECT 1 FROM dispatch_envelope d WHERE d.seq=e.seq) AND e.lane=? AND q.subscriber=? AND q.state IN ('ready','leased') ORDER BY e.seq
