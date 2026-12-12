SELECT topic,key,COUNT(subscriber) AS copies FROM traffic WHERE lane=:lane GROUP BY seq
HAVING COUNT(subscriber)>1 ORDER BY seq
