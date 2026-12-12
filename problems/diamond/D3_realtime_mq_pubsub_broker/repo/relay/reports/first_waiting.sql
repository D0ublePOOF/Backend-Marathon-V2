SELECT subscriber,MIN(seq) AS first_seq FROM traffic WHERE lane=:lane AND state='ready'
GROUP BY subscriber ORDER BY subscriber
