UPDATE review_schedule SET state='leased', lease_epoch=:epoch, owner=:owner,
               deadline=:deadline, lease=:lease WHERE tenant=:tenant AND request=:request;
