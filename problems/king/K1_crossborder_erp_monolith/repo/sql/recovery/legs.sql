SELECT line,warehouse,units FROM closeout_recovery_leg WHERE tenant=? AND recovery=? ORDER BY line DESC,sequence;
