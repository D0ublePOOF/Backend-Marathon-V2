SELECT revision,definition FROM cycle_calendar WHERE tenant=? AND schedule=? ORDER BY revision DESC LIMIT 1;
