SELECT line,source,destination,units FROM dock_closeout_movement WHERE tenant=? AND closeout=? ORDER BY line DESC,source DESC;
