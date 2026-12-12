SELECT v.rowid AS revision, v.ref, v.kind, v.payer, v.payee, v.amount, v.fee, v.origin
FROM vouchers AS v WHERE v.rowid>? ORDER BY v.rowid LIMIT ?;
