SELECT COUNT(CASE WHEN v.kind='P' THEN 1 END) AS posted,
       COUNT(CASE WHEN v.kind='R' THEN 1 END) AS reversed
FROM journal_voucher_stamp AS j JOIN vouchers AS v ON v.ref=j.ref WHERE j.revision<=?;
