SELECT salt,MIN(generation) AS first_generation,MAX(generation) AS last_generation
FROM plans
WHERE tenant=?
GROUP BY salt
ORDER BY salt;
