UPDATE queue SET state='dead',owner=NULL,token=NULL,until_ms=0
    WHERE seq IN (SELECT q.seq FROM queue q JOIN envelopes e ON e.seq=q.seq
                  JOIN dispatch_progress p ON p.seq=q.seq AND p.subscriber=q.subscriber
                  WHERE e.lane=:lane AND q.subscriber=:subscriber AND q.state='leased'
                    AND q.until_ms<=:now AND q.attempts>=:limit)
      AND subscriber=:subscriber;
