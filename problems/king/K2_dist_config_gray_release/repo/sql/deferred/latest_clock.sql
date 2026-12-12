SELECT MAX(observed) FROM review_schedule_event WHERE tenant=:tenant AND request=:request;
