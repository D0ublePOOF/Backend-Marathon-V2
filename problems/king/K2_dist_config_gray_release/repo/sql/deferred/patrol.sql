SELECT epoch,next_due,owner,cutoff,started,expires FROM schedule_patrol WHERE tenant=:tenant;
