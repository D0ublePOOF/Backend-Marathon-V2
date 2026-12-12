SELECT doc,kind,amount
FROM postings
WHERE tenant=?
ORDER BY id;
