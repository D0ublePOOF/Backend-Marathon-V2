SELECT subscriber,key,topic,attempts,generation FROM traffic WHERE lane=:lane AND state='dead'
ORDER BY subscriber,seq
