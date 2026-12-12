SELECT release,label
FROM releases
WHERE tenant=?
ORDER BY release;
