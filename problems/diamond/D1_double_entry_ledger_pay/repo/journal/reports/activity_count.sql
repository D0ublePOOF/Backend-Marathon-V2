SELECT a.account, COUNT(l.ref) AS entries FROM accounts a
LEFT JOIN legs l USING(account) GROUP BY a.account ORDER BY a.account
