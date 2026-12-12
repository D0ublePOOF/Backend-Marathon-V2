SELECT MIN(generation) AS first_generation,MAX(generation) AS last_generation,COUNT(*) AS entries
FROM plans
WHERE tenant=?;
