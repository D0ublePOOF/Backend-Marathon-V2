INSERT INTO impact_summary(tenant,request,report,repairs) VALUES(:tenant,:request,:report,:repairs)
   ON CONFLICT(tenant,request) DO UPDATE SET report=excluded.report,repairs=excluded.repairs;
