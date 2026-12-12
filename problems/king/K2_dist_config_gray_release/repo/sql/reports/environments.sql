SELECT release,target
FROM layers
WHERE tenant=? AND scope='environment'
ORDER BY release,target;
