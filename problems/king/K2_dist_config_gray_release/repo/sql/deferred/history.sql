SELECT revision,type,observed,data FROM review_schedule_event
                 WHERE tenant=:tenant AND request=:request ORDER BY revision;
