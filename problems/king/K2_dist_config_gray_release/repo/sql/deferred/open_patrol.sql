INSERT INTO schedule_patrol(tenant,next_due) VALUES(:tenant,:now)
        ON CONFLICT(tenant) DO NOTHING;
