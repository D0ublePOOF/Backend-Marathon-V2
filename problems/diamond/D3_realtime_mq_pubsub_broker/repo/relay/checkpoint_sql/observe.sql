SELECT q.seq,e.key,q.state,q.attempts,q.generation,q.owner,q.until_ms,d.due
FROM queue q JOIN envelopes e USING(seq) LEFT JOIN dispatch_progress d ON d.seq=q.seq AND d.subscriber=q.subscriber
WHERE e.lane=:lane AND q.subscriber=:group ORDER BY q.seq;
