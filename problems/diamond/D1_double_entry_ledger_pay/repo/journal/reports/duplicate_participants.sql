SELECT ref, account, COUNT(*) AS entries FROM legs GROUP BY ref, account
HAVING COUNT(*)>1 ORDER BY ref, account
