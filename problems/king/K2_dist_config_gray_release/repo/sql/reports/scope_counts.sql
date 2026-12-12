SELECT scope,COUNT(*) AS fragments
FROM layers
WHERE tenant=?
GROUP BY scope
ORDER BY scope;
