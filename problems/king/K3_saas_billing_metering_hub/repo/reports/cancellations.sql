SELECT i.tenant,i.id,i.period,p.cents FROM invoice i JOIN posting p ON i.id=p.invoice AND i.tenant=p.tenant WHERE p.kind='void';
