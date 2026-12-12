SELECT owner, subscriber, COUNT(*) AS settled FROM traffic WHERE lane=:lane AND state='done'
GROUP BY owner,subscriber ORDER BY owner,subscriber
