SELECT warehouse,units
FROM moves
WHERE tenant=? AND reason='receive'
ORDER BY warehouse;
