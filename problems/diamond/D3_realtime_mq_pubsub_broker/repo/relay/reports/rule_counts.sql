SELECT subscriber,COUNT(*) AS routes FROM rules WHERE lane=:lane GROUP BY subscriber ORDER BY subscriber
