SELECT * FROM review_schedule WHERE tenant=:tenant AND state='leased' AND deadline<=:observed
                 ORDER BY deadline, request COLLATE BINARY;
