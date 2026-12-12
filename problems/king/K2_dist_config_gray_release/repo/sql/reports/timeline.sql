SELECT generation,stable,candidate,weight
FROM plans
WHERE tenant=?
ORDER BY generation;
