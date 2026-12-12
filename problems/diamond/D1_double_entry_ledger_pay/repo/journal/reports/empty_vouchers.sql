SELECT v.ref, v.kind FROM vouchers v LEFT JOIN legs l USING(ref) WHERE l.ref IS NULL ORDER BY v.ref
