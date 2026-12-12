UPDATE schedule_patrol SET next_due=:next_due,owner=NULL,cutoff=NULL,started=NULL,expires=NULL
        WHERE tenant=:tenant;
