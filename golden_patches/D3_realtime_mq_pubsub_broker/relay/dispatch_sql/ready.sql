SELECT e.seq,e.key,e.topic,e.payload,q.subscriber,q.attempts,q.generation,d.color,p.due
  FROM queue q
  JOIN envelopes e ON e.seq=q.seq
  JOIN dispatch_progress p ON p.seq=q.seq AND p.subscriber=q.subscriber
  JOIN dispatch_envelope d ON d.seq=e.seq
 WHERE e.lane=:lane AND q.subscriber=:subscriber AND d.color=:color
   AND q.attempts<:limit AND p.due<=:now
   AND (q.state='ready' OR (q.state='leased' AND q.until_ms<=:now))
 ORDER BY e.seq LIMIT 1;
