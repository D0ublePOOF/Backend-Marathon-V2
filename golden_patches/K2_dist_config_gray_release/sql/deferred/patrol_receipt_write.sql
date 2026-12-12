INSERT INTO schedule_patrol_receipt(tenant,epoch,owner,observed,period_ms,result)
        VALUES(:tenant,:epoch,:owner,:now,:period_ms,:result);
