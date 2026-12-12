SELECT generation,stable
FROM plans
WHERE tenant=? AND candidate IS NULL
ORDER BY generation;
