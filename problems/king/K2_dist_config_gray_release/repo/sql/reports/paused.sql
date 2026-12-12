SELECT generation,candidate
FROM plans
WHERE tenant=? AND candidate IS NOT NULL AND weight=0
ORDER BY generation;
