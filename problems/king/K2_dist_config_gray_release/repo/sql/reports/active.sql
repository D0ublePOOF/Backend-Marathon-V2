SELECT p.generation,p.stable,p.candidate,p.weight,p.salt
FROM plans AS p JOIN tenants AS t ON t.tenant=p.tenant AND t.generation=p.generation
WHERE p.tenant=?;
