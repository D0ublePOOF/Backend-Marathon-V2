SELECT summary FROM consumer_mark WHERE lane=:lane AND subscriber=:group AND ordinal>:after ORDER BY ordinal LIMIT :take;
