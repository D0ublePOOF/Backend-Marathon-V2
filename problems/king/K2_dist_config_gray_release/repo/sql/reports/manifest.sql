SELECT release,scope,target,fragment
FROM layers
WHERE tenant=?
ORDER BY release,scope,target;
