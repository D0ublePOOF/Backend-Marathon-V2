SELECT doc,count(*) AS editions FROM revision GROUP BY doc ORDER BY editions DESC,doc;
