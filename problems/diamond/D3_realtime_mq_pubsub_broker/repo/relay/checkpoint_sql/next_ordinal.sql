SELECT COALESCE(MAX(ordinal),0)+1 FROM consumer_mark WHERE lane=:lane AND subscriber=:group;
