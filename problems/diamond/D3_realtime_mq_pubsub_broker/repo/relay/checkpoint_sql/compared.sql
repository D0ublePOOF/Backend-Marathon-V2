SELECT seq,body FROM consumer_mark_item WHERE lane=:lane AND subscriber=:group AND mark=:mark ORDER BY seq;
