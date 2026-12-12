SELECT warehouse,on_hand
FROM bins
WHERE tenant=? AND on_hand<=3
ORDER BY on_hand,warehouse;
