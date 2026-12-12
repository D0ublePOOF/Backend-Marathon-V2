SELECT subscriber,key,attempts,state FROM traffic
WHERE lane=:lane AND attempts>=2 AND state<>'done' ORDER BY subscriber,seq
