SELECT subscriber,owner,key,until_ms FROM traffic WHERE lane=:lane AND state='leased'
ORDER BY until_ms,subscriber,seq
