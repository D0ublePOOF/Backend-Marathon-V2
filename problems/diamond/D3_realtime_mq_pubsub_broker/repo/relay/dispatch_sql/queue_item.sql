SELECT e.key,q.*,de.color,p.due FROM envelopes e JOIN queue q ON q.seq=e.seq
    JOIN dispatch_envelope de ON de.seq=e.seq
    JOIN dispatch_progress p ON p.seq=q.seq AND p.subscriber=q.subscriber
    WHERE e.lane=:lane AND e.key=:key AND q.subscriber=:subscriber;
