SELECT line,ref,destination,rate,variance,units FROM dock_closeout_slip WHERE tenant=? AND closeout=? ORDER BY line;
