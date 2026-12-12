SELECT doc,max(stop-start) AS widest_token FROM term GROUP BY doc ORDER BY widest_token DESC,doc;
