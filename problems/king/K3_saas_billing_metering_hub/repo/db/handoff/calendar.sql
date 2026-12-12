SELECT revision,definition FROM cycle_calendar WHERE tenant=?1 AND schedule=?2 ORDER BY revision DESC LIMIT 1;
