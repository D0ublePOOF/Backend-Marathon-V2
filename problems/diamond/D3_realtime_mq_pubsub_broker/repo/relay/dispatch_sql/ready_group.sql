SELECT d.color, count(*) FILTER (WHERE p.due<=:now) AS waiting,
       count(*) FILTER (WHERE p.due>:now) AS delayed
    FROM queue q JOIN envelopes e ON e.seq=q.seq JOIN dispatch_envelope d ON d.seq=q.seq
    JOIN dispatch_progress p ON p.seq=q.seq AND p.subscriber=q.subscriber
    WHERE e.lane=:lane AND q.subscriber=:subscriber AND q.attempts<:limit
      AND (q.state='ready' OR (q.state='leased' AND q.until_ms<=:now))
    GROUP BY d.color;
