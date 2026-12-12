SELECT doc,sum(length(CAST(body AS BLOB))) AS bytes FROM revision GROUP BY doc;
