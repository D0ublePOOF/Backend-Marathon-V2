SELECT p.ref AS original, r.ref AS receipt, p.amount, p.fee
FROM vouchers r JOIN vouchers p ON p.ref=r.origin ORDER BY original
