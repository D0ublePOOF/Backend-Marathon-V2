SELECT s.revision,v.ref,v.kind,l.delta
FROM journal_voucher_stamp s JOIN vouchers v USING(ref) JOIN legs l USING(ref)
WHERE l.account=? AND s.revision<=? ORDER BY s.revision;
