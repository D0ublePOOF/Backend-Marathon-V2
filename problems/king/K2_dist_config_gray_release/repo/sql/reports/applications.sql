SELECT release,target
FROM layers
WHERE tenant=? AND scope='application'
ORDER BY release,target;
