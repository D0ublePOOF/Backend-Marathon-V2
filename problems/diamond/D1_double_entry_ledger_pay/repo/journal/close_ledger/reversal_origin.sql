SELECT original.ref FROM vouchers AS original JOIN vouchers AS reversal ON reversal.origin=original.ref
WHERE reversal.ref=? AND original.kind='P';
