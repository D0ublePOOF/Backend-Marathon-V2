SELECT warehouse,units FROM moves WHERE tenant=? AND ref=? AND reason='return' ORDER BY id;
