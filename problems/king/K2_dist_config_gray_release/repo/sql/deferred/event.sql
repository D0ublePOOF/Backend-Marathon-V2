INSERT INTO review_schedule_event(tenant,request,revision,type,observed,data)
               SELECT :tenant,:request,COALESCE(MAX(revision),0)+1,:type,:observed,:data
               FROM review_schedule_event WHERE tenant=:tenant AND request=:request;
