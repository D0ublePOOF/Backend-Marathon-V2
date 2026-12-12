SELECT line,ref,variance FROM closeout_recovery_value WHERE tenant=? AND recovery=? ORDER BY line DESC;
