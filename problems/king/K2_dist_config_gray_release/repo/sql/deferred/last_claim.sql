SELECT observed FROM review_schedule_event WHERE tenant=:tenant AND request=:request AND type='claim'
ORDER BY revision DESC LIMIT 1;
