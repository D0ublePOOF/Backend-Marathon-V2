SELECT ordinal,bucket,contents FROM clearance_evidence WHERE tenant=? AND packet=? AND ordinal>? ORDER BY ordinal LIMIT ?;
