SELECT key,topic,COUNT(subscriber) AS copies FROM traffic WHERE lane=:lane GROUP BY seq ORDER BY seq
