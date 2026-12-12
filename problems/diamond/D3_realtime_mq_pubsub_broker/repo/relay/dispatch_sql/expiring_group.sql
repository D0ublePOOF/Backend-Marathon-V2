SELECT e.key,q.*,p.due,d.color FROM queue q JOIN envelopes e ON e.seq=q.seq
    JOIN dispatch_progress p ON p.seq=q.seq AND p.subscriber=q.subscriber
    JOIN dispatch_envelope d ON d.seq=q.seq
    WHERE e.lane=:lane AND q.subscriber=:subscriber AND q.state='leased'
      AND q.until_ms<=:now AND q.attempts>=:limit ORDER BY e.seq;
