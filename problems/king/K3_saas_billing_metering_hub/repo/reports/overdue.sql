SELECT u.tenant,u.id,u.covered FROM usage u JOIN pack p ON u.tenant=p.tenant AND u.pack=p.id WHERE u.instant>=p.expires AND u.covered>0;
