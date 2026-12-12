SELECT payer, payee, COUNT(*) AS transfers FROM live_transfers
GROUP BY payer, payee ORDER BY payer, payee
