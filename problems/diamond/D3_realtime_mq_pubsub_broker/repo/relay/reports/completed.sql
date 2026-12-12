SELECT subscriber,key,attempts FROM traffic WHERE lane=:lane AND state='done' ORDER BY subscriber,seq
