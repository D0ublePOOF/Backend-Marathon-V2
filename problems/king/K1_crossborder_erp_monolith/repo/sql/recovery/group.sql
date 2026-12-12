SELECT line,ref,variance FROM dock_closeout_slip WHERE tenant=? AND closeout=? ORDER BY line DESC;
