SELECT word,count(DISTINCT doc) AS folios FROM term GROUP BY word ORDER BY folios DESC,word;
