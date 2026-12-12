SELECT candidate,weight,generation
FROM plans
WHERE tenant=? AND candidate IS NOT NULL
ORDER BY generation;
