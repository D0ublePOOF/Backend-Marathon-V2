SELECT owner,observed,period_ms,result FROM schedule_patrol_receipt WHERE tenant=:tenant AND epoch=:epoch;
