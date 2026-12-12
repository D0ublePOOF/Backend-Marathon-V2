UPDATE schedule_patrol SET epoch=:epoch,owner=:owner,cutoff=:now,started=:now,expires=:expires
        WHERE tenant=:tenant;
