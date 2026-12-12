SELECT id,substr(body,1,32) AS lead FROM doc WHERE retired=0 ORDER BY id;
