SELECT m.ticket,m.target,m.next_weight,m.witness, a.request AS approved_request,
   i.rebuilds FROM sample_manifest m LEFT JOIN sample_approval a ON a.tenant=m.tenant AND a.ticket=m.ticket
   JOIN sample_index i ON i.tenant=m.tenant AND i.ticket=m.ticket
   WHERE m.tenant=:tenant AND (:after IS NULL OR m.ticket>:after) ORDER BY m.ticket LIMIT :count;
