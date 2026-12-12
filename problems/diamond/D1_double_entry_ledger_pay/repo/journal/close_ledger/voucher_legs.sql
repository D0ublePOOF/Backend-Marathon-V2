SELECT l.ref, l.position, l.account, l.delta
FROM journal_voucher_stamp AS j JOIN legs AS l ON l.ref=j.ref
WHERE j.revision<=? ORDER BY j.revision, l.position;
