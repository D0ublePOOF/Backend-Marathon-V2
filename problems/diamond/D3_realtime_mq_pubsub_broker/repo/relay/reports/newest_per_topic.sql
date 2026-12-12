SELECT topic,MAX(seq) AS last_publication FROM envelopes WHERE lane=:lane GROUP BY topic ORDER BY topic
