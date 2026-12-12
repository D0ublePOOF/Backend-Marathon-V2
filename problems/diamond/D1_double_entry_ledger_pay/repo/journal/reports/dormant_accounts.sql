SELECT a.account, a.opening FROM accounts a WHERE a.account<>'@fees'
AND NOT EXISTS (SELECT 1 FROM legs l WHERE l.account=a.account) ORDER BY a.account
