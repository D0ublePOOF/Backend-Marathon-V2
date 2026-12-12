SELECT topic, COUNT(*) AS envelopes FROM envelopes WHERE lane=:lane GROUP BY topic ORDER BY topic
