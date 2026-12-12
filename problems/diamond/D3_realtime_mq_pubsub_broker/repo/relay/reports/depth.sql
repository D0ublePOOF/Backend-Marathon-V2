SELECT subscriber,state,COUNT(*) AS deliveries FROM traffic WHERE lane=:lane AND subscriber IS NOT NULL
GROUP BY subscriber,state ORDER BY subscriber,state
