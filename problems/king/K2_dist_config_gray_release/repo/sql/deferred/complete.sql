UPDATE review_schedule SET state='complete', owner=NULL, deadline=NULL, lease=NULL, plan=:plan
                   WHERE tenant=:tenant AND request=:request;
