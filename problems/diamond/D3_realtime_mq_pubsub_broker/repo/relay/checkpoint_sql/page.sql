SELECT body FROM consumer_mark_item WHERE lane=:lane AND subscriber=:group AND mark=:mark AND seq>:after
AND (:state='any' OR state=:state) ORDER BY seq LIMIT :take;
