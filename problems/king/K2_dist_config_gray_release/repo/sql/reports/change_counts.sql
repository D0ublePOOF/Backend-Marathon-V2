SELECT action,COUNT(*) AS total
FROM changes
WHERE tenant=?
GROUP BY action
ORDER BY action;
