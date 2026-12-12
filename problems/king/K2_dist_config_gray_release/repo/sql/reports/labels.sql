SELECT label,COUNT(*) AS occurrences
FROM releases
WHERE tenant=?
GROUP BY label
ORDER BY label;
