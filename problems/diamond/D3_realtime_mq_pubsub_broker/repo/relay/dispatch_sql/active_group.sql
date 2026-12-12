SELECT d.color, count(*) AS amount
    FROM queue q JOIN envelopes e ON e.seq=q.seq JOIN dispatch_envelope d ON d.seq=q.seq
    WHERE e.lane=:lane AND q.subscriber=:subscriber AND q.state='leased' AND q.until_ms>:now
    GROUP BY d.color;
