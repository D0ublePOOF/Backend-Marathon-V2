SELECT stage,station,revision FROM recount_audit WHERE tenant=? AND packet=? AND recount=? ORDER BY CASE stage WHEN 'stage' THEN 0 ELSE 1 END;
