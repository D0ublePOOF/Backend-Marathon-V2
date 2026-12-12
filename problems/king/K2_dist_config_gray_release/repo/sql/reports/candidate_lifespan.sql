SELECT candidate,MIN(generation) AS opened,MAX(generation) AS latest_touch
FROM plans
WHERE tenant=? AND candidate IS NOT NULL
GROUP BY candidate
ORDER BY candidate;
