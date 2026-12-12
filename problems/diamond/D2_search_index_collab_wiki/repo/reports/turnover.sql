SELECT doc,max(rev)-min(rev) AS changes FROM revision GROUP BY doc ORDER BY changes DESC,doc;
