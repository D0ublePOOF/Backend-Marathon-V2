SELECT attempts,COUNT(*) AS deliveries FROM traffic WHERE lane=:lane AND subscriber IS NOT NULL
GROUP BY attempts ORDER BY attempts
