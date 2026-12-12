SELECT scope,target,COUNT(*) AS versions
FROM layers
WHERE tenant=? AND scope!='global'
GROUP BY scope,target
ORDER BY scope,target;
