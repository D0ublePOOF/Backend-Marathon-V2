SELECT generation,stable,candidate,weight,salt
FROM plans
WHERE tenant=? AND operation='rollback'
ORDER BY generation;
