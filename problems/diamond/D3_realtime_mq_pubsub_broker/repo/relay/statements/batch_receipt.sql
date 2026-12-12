SELECT fingerprint,reply
FROM settlement_receipts
WHERE lane=? AND subscriber=? AND batch=?
