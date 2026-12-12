UPDATE schedule_patrol SET epoch=:epoch,owner=:owner,cutoff=:cutoff,started=:now,expires=:expires
        WHERE tenant=:tenant;
