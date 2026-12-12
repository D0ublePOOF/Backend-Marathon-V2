SELECT subscriber,key,state,generation FROM traffic WHERE lane=:lane AND generation>0 ORDER BY seq,subscriber
