SELECT e.key, q.token, q.generation, q.attempts AS attempt, q.until_ms AS until
FROM queue q
JOIN envelopes e ON q.seq=e.seq
WHERE NOT EXISTS (SELECT 1 FROM dispatch_envelope d WHERE d.seq=e.seq) AND e.lane=? AND q.subscriber=? AND q.state='leased' AND q.until_ms<=?
ORDER BY q.seq
LIMIT 30
