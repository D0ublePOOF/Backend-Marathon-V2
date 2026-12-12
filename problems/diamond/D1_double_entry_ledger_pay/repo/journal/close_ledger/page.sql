SELECT j.revision, v.ref, v.kind, v.payer, v.payee, v.amount, v.fee, v.origin
FROM journal_voucher_stamp AS j JOIN vouchers AS v ON v.ref=j.ref
WHERE j.revision>? AND j.revision<=? ORDER BY j.revision LIMIT ?;
