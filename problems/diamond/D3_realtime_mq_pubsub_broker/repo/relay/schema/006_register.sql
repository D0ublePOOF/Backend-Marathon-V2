CREATE VIEW IF NOT EXISTS traffic AS SELECT e.lane,e.key,e.topic,e.seq,
 q.subscriber,q.state,q.attempts,q.generation,q.owner,q.until_ms
 FROM envelopes e LEFT JOIN queue q USING(seq);
