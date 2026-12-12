SELECT warehouse, ref, units, reason FROM moves WHERE tenant=? ORDER BY id;
