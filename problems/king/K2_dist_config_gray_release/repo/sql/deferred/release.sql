UPDATE review_schedule SET state='waiting', owner=NULL, deadline=NULL, lease=NULL
                  WHERE tenant=:tenant AND request=:request;
