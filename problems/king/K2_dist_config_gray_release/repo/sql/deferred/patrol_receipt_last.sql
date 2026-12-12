SELECT owner,observed,result FROM schedule_patrol_receipt WHERE tenant=:tenant
        ORDER BY epoch DESC LIMIT 1;
