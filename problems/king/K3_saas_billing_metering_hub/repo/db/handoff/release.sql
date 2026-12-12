SELECT period,due,seal,position FROM production_release WHERE tenant=?1 AND manifest=?2 ORDER BY position;
